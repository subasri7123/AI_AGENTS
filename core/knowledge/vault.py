# ==============================================================================
# OmniAgent Engineering Knowledge Vault & RAG Engine
# ==============================================================================
import os
import json
import logging
from typing import Dict, Any, List, Optional
from sqlalchemy import select, delete as sql_delete, desc
from core.db.engine import AsyncSessionLocal, init_pg_tables
from core.db.schema import KnowledgeDocument, KnowledgeChunk, HAS_PGVECTOR
from core.memory.embeddings import embedding_service
from core.knowledge.extractor import document_extractor
from core.knowledge.chunker import document_chunker
from core.llm_adapter import LLMAdapter

logger = logging.getLogger("OmniAgent.Knowledge.Vault")

class KnowledgeVault:
    """Enterprise RAG engine for engineering datasheets, manuals, and technical notes."""

    async def ingest_document(
        self,
        file_path: str,
        metadata: Optional[Dict[str, Any]] = None,
        user_id: str = "default_user"
    ) -> Dict[str, Any]:
        """Ingests a document through extraction, chunking, embedding, and pgvector persistence."""
        meta = metadata or {}
        extracted = document_extractor.extract(file_path)
        filename = extracted["filename"]
        file_hash = extracted["file_hash"]
        page_count = extracted["page_count"]
        pages = extracted["pages"]

        if not pages:
            raise ValueError(f"No readable content could be extracted from {filename}")

        # Chunk document
        chunks = document_chunker.chunk_document_pages(pages)
        if not chunks:
            raise ValueError(f"Document chunking produced 0 chunks for {filename}")

        async with AsyncSessionLocal() as session:
            # Check for existing document with same hash to avoid duplicates
            existing = await session.execute(
                select(KnowledgeDocument).where(KnowledgeDocument.file_hash == file_hash)
            )
            old_doc = existing.scalar_one_or_none()
            if old_doc:
                # Remove old chunks before re-indexing
                await session.execute(
                    sql_delete(KnowledgeChunk).where(KnowledgeChunk.document_id == old_doc.id)
                )
                doc = old_doc
                doc.page_count = page_count
                doc.project_name = meta.get("project_name", old_doc.project_name)
                doc.component = meta.get("component", old_doc.component)
                doc.manufacturer = meta.get("manufacturer", old_doc.manufacturer)
            else:
                doc = KnowledgeDocument(
                    filename=filename,
                    component=meta.get("component", ""),
                    manufacturer=meta.get("manufacturer", ""),
                    revision=meta.get("revision", "v1.0"),
                    source_url=meta.get("source_url", ""),
                    file_hash=file_hash,
                    storage_path=file_path,
                    page_count=page_count,
                    project_name=meta.get("project_name", ""),
                    user_id=user_id
                )
                session.add(doc)
                await session.flush()

            doc_id = doc.id

            # Embed and insert chunks
            for chk in chunks:
                vec = await embedding_service.embed(chk["content"])
                
                chunk_rec = KnowledgeChunk(
                    document_id=doc_id,
                    chunk_index=chk.get("chunk_index", 0),
                    content=chk["content"],
                    page_number=chk.get("page_number", 1),
                    section=chk.get("section", ""),
                    embedding=vec if HAS_PGVECTOR else json.dumps(vec)
                )
                session.add(chunk_rec)

            await session.commit()
            await session.refresh(doc)

        logger.info(f"Successfully ingested {filename}: {page_count} pages, {len(chunks)} chunks into Knowledge Vault")
        return {
            "id": doc_id,
            "filename": filename,
            "page_count": page_count,
            "chunk_count": len(chunks),
            "component": meta.get("component", ""),
            "file_hash": file_hash
        }

    async def search(
        self,
        query: str,
        project_name: Optional[str] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """Hybrid search combining pgvector cosine similarity and keyword matching."""
        query_vec = await embedding_service.embed(query)
        q_terms = [t.lower() for t in query.replace("-", " ").replace("_", " ").split() if len(t) > 2]

        results = []

        async with AsyncSessionLocal() as session:
            if HAS_PGVECTOR:
                # Retrieve candidate pool via vector distance
                dist_col = KnowledgeChunk.embedding.cosine_distance(query_vec).label("distance")
                stmt = (
                    select(KnowledgeChunk, KnowledgeDocument, dist_col)
                    .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
                )
                if project_name:
                    stmt = stmt.where(KnowledgeDocument.project_name == project_name)

                stmt = stmt.order_by("distance").limit(40)
                rows = (await session.execute(stmt)).all()

                scored = []
                for chunk, doc, dist in rows:
                    text_blob = f"{chunk.content} {doc.component or ''} {doc.filename or ''}".lower()
                    kw_hits = sum(1 for term in q_terms if term in text_blob)
                    # Hybrid score: base cosine similarity (1.0 - dist) + bonus for exact keyword hits
                    base_similarity = 1.0 - (float(dist) if dist is not None else 1.0)
                    score = base_similarity + (kw_hits * 2.0)
                    scored.append((score, chunk, doc))

                scored.sort(key=lambda x: x[0], reverse=True)
                for _, chunk, doc in scored[:limit]:
                    results.append({
                        "document_id": doc.id,
                        "filename": doc.filename,
                        "component": doc.component,
                        "manufacturer": doc.manufacturer,
                        "page_number": chunk.page_number,
                        "section": chunk.section,
                        "content": chunk.content,
                        "project_name": doc.project_name
                    })
            else:
                # Keyword fallback for non-pgvector environments
                stmt = (
                    select(KnowledgeChunk, KnowledgeDocument)
                    .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
                )
                if project_name:
                    stmt = stmt.where(KnowledgeDocument.project_name == project_name)

                rows = (await session.execute(stmt.limit(100))).all()
                scored = []
                for chunk, doc in rows:
                    content_lower = f"{chunk.content} {doc.component or ''} {doc.filename or ''}".lower()
                    score = sum(1 for term in q_terms if term in content_lower)
                    if score > 0:
                        scored.append((score, chunk, doc))

                scored.sort(key=lambda x: x[0], reverse=True)
                for score, chunk, doc in scored[:limit]:
                    results.append({
                        "document_id": doc.id,
                        "filename": doc.filename,
                        "component": doc.component,
                        "manufacturer": doc.manufacturer,
                        "page_number": chunk.page_number,
                        "section": chunk.section,
                        "content": chunk.content,
                        "project_name": doc.project_name
                    })

        return results

    async def get_answer_with_provenance(
        self,
        query: str,
        project_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Synthesizes an engineering answer with strict citations to source documents and page numbers."""
        chunks = await self.search(query, project_name=project_name, limit=4)
        if not chunks:
            return {
                "answer": "No relevant engineering documentation found in the knowledge vault for this inquiry.",
                "sources": [],
                "query": query
            }

        context_snippets = []
        sources = []
        for idx, c in enumerate(chunks, 1):
            source_entry = {
                "document": c["filename"],
                "component": c["component"],
                "page": c["page_number"],
                "section": c["section"],
                "snippet": c["content"][:200] + "..." if len(c["content"]) > 200 else c["content"]
            }
            sources.append(source_entry)
            context_snippets.append(
                f"[Source {idx} | Document: {c['filename']} | Page: {c['page_number']} | Section: {c['section']}]\n{c['content']}"
            )

        context_block = "\n\n".join(context_snippets)
        prompt = (
            f"You are the OmniAgent Senior Engineering Specialist. Answer the following technical question "
            f"strictly using the verified documentation provided below. "
            f"Cite the source document and page number explicitly in your answer.\n\n"
            f"DOCUMENTATION CONTEXT:\n{context_block}\n\n"
            f"QUESTION: {query}\n\n"
            f"ENGINEERING ANSWER (with citations):"
        )

        try:
            llm_response = await LLMAdapter.generate_response(
                prompt=prompt,
                system_instruction="You are a rigorous engineering AI. Provide precise, fact-based answers with page citations."
            )
            answer_text = llm_response if isinstance(llm_response, str) else llm_response.get("text", "")

        except Exception as e:
            logger.warning(f"LLM call failed for knowledge question: {e}. Using deterministic synthesis.")
            # Deterministic fallback when offline
            answer_text = f"Based on {chunks[0]['filename']} (Page {chunks[0]['page_number']}): {chunks[0]['content']}"

        return {
            "answer": answer_text,
            "sources": sources,
            "query": query
        }

    async def list_documents(
        self, 
        project_name: Optional[str] = None, 
        user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List indexed documents."""
        async with AsyncSessionLocal() as session:
            stmt = select(KnowledgeDocument).order_by(desc(KnowledgeDocument.id))
            if project_name:
                stmt = stmt.where(KnowledgeDocument.project_name == project_name)
            if user_id:
                stmt = stmt.where(KnowledgeDocument.user_id == user_id)
            rows = (await session.execute(stmt)).scalars().all()
            return [
                {
                    "id": r.id,
                    "filename": r.filename,
                    "component": r.component,
                    "manufacturer": r.manufacturer,
                    "revision": r.revision,
                    "page_count": r.page_count,
                    "project_name": r.project_name,
                    "created_at": r.created_at
                }
                for r in rows
            ]

    async def delete_document(self, doc_id: int) -> bool:
        """Permanently delete a document and all its indexed chunks."""
        async with AsyncSessionLocal() as session:
            doc = (await session.execute(select(KnowledgeDocument).where(KnowledgeDocument.id == doc_id))).scalar_one_or_none()
            if not doc:
                return False
            await session.execute(sql_delete(KnowledgeChunk).where(KnowledgeChunk.document_id == doc_id))
            await session.execute(sql_delete(KnowledgeDocument).where(KnowledgeDocument.id == doc_id))
            await session.commit()
            return True

knowledge_vault = KnowledgeVault()
