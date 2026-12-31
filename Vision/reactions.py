"""Build the reverse lookup from the same object catalog as the app."""
from pathlib import Path
from collections import defaultdict
import json
base=Path(__file__).resolve().parents[1]
groups=defaultdict(list)
for o in json.loads((base/'Vision/objects.json').read_text()):
    groups[o['action']].append(o['label'])
titles={a['name']:a['title'] for a in json.loads((base/'Model/actions.json').read_text())}
orange={'Knead':'Pet','Wash':'Pet','Pounce':'Jump','Startle':'Jump','Roll':'Jump','Ball':'Jump','Butterfly':'Jump','Dance':'Wave','Sneak':'Sit','Scratch':'Sit','Sneeze':'Sit','Mouse':'Sit','Shake':'Sit'}
titles.update(Pet='Жмурится от ласки',Mouse='Играет с игрушечной мышью',Scratch='Чешет ухо',Sleep='Сон по команде',Sit='Садится')
rows=['# Реакции на предметы обоев','',f'{sum(map(len,groups.values()))} объектов, {len(groups)} реакции Мяты и {len({orange.get(k,k) for k in groups})} реакций Пирожка. В последнем столбце указано действие рыжего Пирожка для тех же объектов.','',
      'Сон запускается только по команде. Для автоматического действия нужны видимый предмет и место рядом с ним. «Окно» в списке означает окно на изображении. Карабканье на настоящие окна приложений работает отдельно.','',
      '| Мята | Количество | Распознанные объекты | Пирожок |','|---|---:|---|---|']
for name,labels in groups.items():
    rows.append(f"| {titles[name]} (`{name}`) | {len(labels)} | {', '.join(sorted(labels))} | {titles[orange.get(name,name)]} |")
(base/'Docs/Reactions.md').write_text('\n'.join(rows)+'\n')
