with open('bot.py', encoding='utf-8') as f:
    for i, l in enumerate(f):
        if 'do_delete' in l:
            print(f'{i+1}: {l.strip()}')
