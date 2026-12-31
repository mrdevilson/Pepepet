"""Build the reverse lookup from the same object catalog as the app."""
from pathlib import Path
from collections import defaultdict
import json
base=Path(__file__).resolve().parents[1]
groups=defaultdict(list)
for o in json.loads((base/'Vision/objects.json').read_text(encoding='utf-8')):
    groups[o['action']].append(o['label'])
titles={a['name']:a['title'] for a in json.loads((base/'Model/actions.json').read_text(encoding='utf-8'))}
orange={'Knead':'Pet','Wash':'Pet','Pounce':'Jump','Startle':'Jump','Roll':'Jump','Ball':'Jump','Butterfly':'Jump','Dance':'Wave','Sneak':'Sit','Scratch':'Sit','Sneeze':'Sit','Mouse':'Sit','Shake':'Sit'}
titles.update(Pet='Жмурится от ласки',Mouse='Играет с игрушечной мышью',Scratch='Чешет ухо',Sleep='Сон по команде',Sit='Садится')
rows=['# Реакции на предметы обоев','',f'{sum(map(len,groups.values()))} объектов, {len(groups)} реакции Мяты и {len({orange.get(k,k) for k in groups})} реакций Пирожка. В последнем столбце указано действие рыжего Пирожка для тех же объектов.','',
      'Сон запускается только по команде. Для автоматического действия нужны видимый предмет и место рядом с ним. «Окно» в списке означает окно на изображении. Карабканье на настоящие окна приложений работает отдельно.','',
      '| Мята | Количество | Распознанные объекты | Пирожок |','|---|---:|---|---|']
for name,labels in groups.items():
    rows.append(f"| {titles[name]} (`{name}`) | {len(labels)} | {', '.join(sorted(labels))} | {titles[orange.get(name,name)]} |")
(base/'Docs/Reactions.md').write_text('\n'.join(rows)+'\n',encoding='utf-8')

# Reuse the UI translations, including the same per-cat fallback actions.
en={row.split('|')[0]:row.split('|')[1] for row in (base/'Mac/Strings.txt').read_text(encoding='utf-8').splitlines() if row and not row.startswith('#')}
titles={item['name']:en[item['title']] for item in json.loads((base/'Model/actions.json').read_text(encoding='utf-8'))}
titles.update(Pet='Enjoy petting',Sleep='Sleep on command',Mouse='Play with a toy mouse')
rows=['# Wallpaper reactions','',f"{sum(map(len,groups.values()))} objects trigger {len(groups)} different actions for Mint and {len({orange.get(k,k) for k in groups})} for Pirog.",'',
      'Automatic visits require a visible object and a safe spot nearby. Sleep is manual. A window in this table is part of the image. Climbing application windows works separately.','',
      '| Mint | Count | Objects | Pirog |','|---|---:|---|---|']
for name,labels in groups.items():
    rows.append(f"| {titles[name]} (`{name}`) | {len(labels)} | {', '.join(sorted(en[label] for label in labels))} | {titles[orange.get(name,name)]} |")
(base/'Docs/Reactions.en.md').write_text('\n'.join(rows)+'\n',encoding='utf-8')
