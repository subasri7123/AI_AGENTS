with open('/home/ubuntu/personal-ai-agent/bot/telegram_bot.py', 'r') as f:
    lines = f.read().split('\n')

for i in range(len(lines)):
    if 'text = "🔵 OMNIAGENT HEALTH' in lines[i]:
        lines[i] = '        text = "🔵 OMNIAGENT HEALTH\\n\\n"'
    elif 'text += f"{s(ss.get(\'api\', {}).get(\'status\', \'\'))} API:' in lines[i]:
        lines[i] = '        text += f"{s(ss.get(\'api\', {}).get(\'status\', \'\'))} API: {ss.get(\'api\', {}).get(\'status\', \'\').upper()}\\n"'
    elif 'text += f"{s(db.get(\'status\', \'\'))} Database:' in lines[i]:
        lines[i] = '        text += f"{s(db.get(\'status\', \'\'))} Database: {db.get(\'status\', \'\').upper()} ({db_type}, {db_size} MB)\\n"'
    elif 'text += f"{s(red.get(\'status\', \'\'))} Redis:' in lines[i]:
        lines[i] = '        text += f"{s(red.get(\'status\', \'\'))} Redis: {red.get(\'status\', \'\').upper()}\\n"'
    elif 'text += f"{s(sch.get(\'status\', \'\'))} Scheduler:' in lines[i]:
        lines[i] = '        text += f"{s(sch.get(\'status\', \'\'))} Scheduler: {sch.get(\'status\', \'\').upper()} ({sch_jobs} jobs active)\\n"'
    elif 'Telegram:' in lines[i] and 'POLLING' in lines[i]:
        lines[i] = '        text += f\"{\'✅\' if tg.get(\'polling\') else s(tg.get(\'status\', \'\'))} Telegram: {\'POLLING\' if tg.get(\'polling\') else tg.get(\'status\', \'\').upper()}\\n\"'
    elif 'Email:' in lines[i] and 'em.get' in lines[i]:
        lines[i] = '        text += f"{s(em.get(\'status\', \'\'))} Email: {em.get(\'status\', \'\').upper().replace(\'_\', \' \')}\\n"'
    elif 'News:' in lines[i] and 'nw.get' in lines[i]:
        lines[i] = '        text += f"{s(nw.get(\'status\', \'\'))} News: {\'LIVE\' if nw.get(\'status\') == \'healthy\' else nw.get(\'status\', \'\').upper()} ({nw_count} feeds)\\n"'
    elif 'LLM:' in lines[i] and 'llm.get' in lines[i]:
        lines[i] = '        text += f"{s(llm.get(\'status\', \'\'))} LLM: {llm.get(\'status\', \'\').upper()} ({llm_prov})\\n"'
    elif 'S3:' in lines[i] and 's3_conf' in lines[i]:
        lines[i] = '        text += f\"{\'✅\' if s3_conf else \'⚠️\'} S3: {\'CONFIGURED\' if s3_conf else \'NOT CONFIGURED\'}\\n\"'
    elif 'Backup:' in lines[i] and 'bk.get' in lines[i]:
        lines[i] = '        text += f"{s(bk.get(\'status\', \'\'))} Backup: {bk.get(\'status\', \'\').upper().replace(\'_\', \' \')}\\n\\n"'
    elif 'Pending Approvals:' in lines[i]:
        lines[i] = '        text += f"Pending Approvals: {h.get(\'pending_approvals\', 0)}\\n"'
    elif 'Dead Letter Jobs:' in lines[i]:
        lines[i] = '        text += f"Dead Letter Jobs: {h.get(\'dead_letter_jobs\', 0)}\\n"'
    elif 'Active Reminders:' in lines[i]:
        lines[i] = '        text += f"Active Reminders: {h.get(\'active_reminders\', 0)}\\n\\n"'

# Remove empty lines introduced by mistake
new_lines = []
for line in lines:
    if line.strip() == '"':
        continue
    new_lines.append(line)

with open('/home/ubuntu/personal-ai-agent/bot/telegram_bot.py', 'w') as f:
    f.write('\n'.join(new_lines))
