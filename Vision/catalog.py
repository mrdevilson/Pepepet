"""Editorial wallpaper vocabulary. Numeric ids 0–90 keep the detector's COCO mapping."""
import json
from pathlib import Path

# Russian UI name, English contrastive prompt, most appropriate mint-cat clip.
groups={
'Дом и рабочий стол':[
('Ноутбук','laptop computer','Typing'),('Телефон','smartphone','Call'),
('Клавиатура','computer keyboard','Typing'),('Мышь','computer mouse','Mouse'),
('Телевизор','television','Sit'),('Пульт','remote control','Knead'),
('Книга','book','Read'),('Часы','clock','Startle'),('Растение','potted plant','Sniff'),
('Ваза','flower vase','Sniff'),('Стол','dining table','Sit'),('Стул','chair','Sit'),
('Диван','couch','Knead'),('Кровать','bed','Sleep'),('Медвежонок','teddy bear','Pet'),
('Ножницы','scissors','Startle'),('Фен','hair dryer','Shake'),('Зубная щётка','toothbrush','Wash'),
('Унитаз','toilet','Sneak'),('Монитор','desktop computer monitor','Typing'),
('Наушники','headphones','Dance'),('Фотоаппарат','camera','Wave'),('Планшет','tablet computer','Typing'),
('Игровой контроллер','game controller','Knead'),('Гитара','guitar','Dance'),
('Пианино','piano','Knead'),('Микрофон','microphone','Dance'),('Колонка','speaker','Dance'),
('Настольная лампа','desk lamp','Sniff'),('Свеча','candle','Sit'),('Камин','fireplace','Sleep'),
('Подушка','pillow','Knead'),('Плед','folded blanket','Knead'),('Ковёр','rug','Roll'),
('Кресло','armchair','Stretch'),('Полка','wooden shelf','Sit'),('Окно','window','Sit'),
('Зеркало','mirror','Wave'),('Картина','framed painting','Sit'),('Коробка','cardboard box','Pounce'),
('Аквариум','fish tank','Sneak'),('Шкаф','wardrobe','Sniff'),('Дверь','door','Sniff'),
('Будильник','alarm clock','Startle'),('Блокнот','paper notebook','Knead')],
'Растения и природа':[
('Цветы','flowers in bloom','Sniff'),('Букет','bouquet of flowers','Sniff'),('Роза','rose flower','Sniff'),
('Подсолнух','sunflower','Sniff'),('Кактус','cactus','Sneak'),('Гриб','mushroom','Sniff'),
('Дерево','tree','Scratch'),('Пальма','palm tree','Stretch'),('Ёлка','christmas tree','Ball'),
('Трава','green grass','Roll'),('Листья','leaves','Pounce'),('Сакура','cherry blossom','Sniff'),
('Скала','cliff','Sit'),('Гора','mountain peak','Stretch'),('Озеро','lake','Sit'),
('Река','river','Sit'),('Водопад','waterfall','Shake'),('Море','ocean waves','Shake'),
('Пляж','sandy beach','Shades'),('Снег','snow','Sneeze'),('Луна','moon','Sit'),
('Солнце','sunset','Shades'),('Звёзды','starry sky','Sit'),('Планета','planet','Ball'),
('Облако','cloud','Sleep'),('Радуга','rainbow','Dance'),('Камень','rock','Sit'),
('Костёр','campfire','Sit'),('Снежинка','snowflake','Pounce'),('Молния','lightning bolt','Startle')],
'Животные и люди':[
('Человек','person','Wave'),('Птица','bird','Sneak'),('Кошка','cat','Wave'),('Собака','dog','Startle'),
('Лошадь','horse','Wave'),('Овца','sheep','Pet'),('Корова','cow','Sniff'),('Слон','elephant','Startle'),
('Медведь','bear','Sneak'),('Зебра','zebra','Wave'),('Жираф','giraffe','Stretch'),
('Бабочка','butterfly','Butterfly'),('Рыба','fish','Pounce'),('Кролик','rabbit','Sniff'),
('Лиса','fox','Sneak'),('Волк','wolf','Startle'),('Олень','deer','Sit'),('Белка','squirrel','Pounce'),
('Панда','panda','Roll'),('Тигр','tiger','Startle'),('Лягушка','frog','Wave'),
('Пчела','bee','Butterfly'),('Сова','owl','Sit'),('Кит','whale','Sit'),('Дельфин','dolphin','Wave')],
'Еда и кухня':[
('Бутылка','bottle','Sniff'),('Бокал','wine glass','Sniff'),('Чашка','cup','Sniff'),
('Вилка','fork','Beg'),('Нож','knife','Sneak'),('Ложка','spoon','Beg'),('Миска','bowl','Beg'),
('Банан','banana','Sniff'),('Яблоко','apple','Sniff'),('Бутерброд','sandwich','Beg'),
('Апельсин','orange','Ball'),('Брокколи','broccoli','Sniff'),('Морковь','carrot','Sniff'),
('Хот-дог','hot dog','Beg'),('Пицца','pizza','Beg'),('Пончик','donut','Beg'),('Торт','cake','Beg'),
('Микроволновка','microwave oven','Beg'),('Духовка','oven','Beg'),('Тостер','toaster','Startle'),
('Раковина','sink','Wash'),('Холодильник','refrigerator','Beg')],
'Улица и транспорт':[
('Машина','car','Sit'),('Велосипед','bicycle','Sniff'),('Мотоцикл','motorcycle','Startle'),
('Самолёт','airplane','Wave'),('Автобус','bus','Wave'),('Поезд','train','Wave'),
('Грузовик','truck','Startle'),('Лодка','boat','Sit'),('Светофор','traffic light','Sit'),
('Гидрант','fire hydrant','Sniff'),('Стоп','stop sign','Sit'),('Паркомат','parking meter','Sniff'),
('Скамейка','bench','Stretch'),('Мост','bridge','Sit'),('Маяк','lighthouse','Sit'),
('Небоскрёб','skyscraper','Stretch'),('Замок','castle','Sit'),('Палатка','camping tent','Sleep'),
('Фонарь','street light','Butterfly'),('Дом','house','Sit')],
'Игры и вещи':[
('Рюкзак','backpack','Sniff'),('Зонт','umbrella','Shake'),('Сумка','handbag','Sniff'),
('Галстук','necktie','Pounce'),('Чемодан','suitcase','Knead'),('Фрисби','frisbee','Pounce'),
('Лыжи','skis','Stretch'),('Сноуборд','snowboard','Roll'),('Мяч','sports ball','Ball'),
('Воздушный змей','kite','Butterfly'),('Бита','baseball bat','Sniff'),('Перчатка','baseball glove','Knead'),
('Скейтборд','skateboard','Roll'),('Сёрф','surfboard','Shake'),('Ракетка','tennis racket','Ball'),
('Клубок','ball of yarn','Ball'),('Воздушный шар','balloon','Pounce'),('Подарок','wrapped gift','Sniff')]}
if __name__=='__main__':
    from analyze import NAMES
    records=[];extra=101
    for group,rows in groups.items():
        for label,prompt,action in rows:
            if label in NAMES:kind=NAMES.index(label)
            else:kind=extra;extra+=1
            records.append(dict(kind=kind,label=label,prompt=prompt,action=action,group=group))
    assert len(set(x['kind'] for x in records))==len(records)
    assert {r['label'] for r in records}.issuperset(set(NAMES)-{'—'})
    here=Path(__file__).resolve().parent
    names={x['name']:x['title'] for x in json.loads((here.parent/'Model/actions.json').read_text())}
    lines=['# Предметы и реакции Мяты','',f'Подборка из {len(records)} предметов и деталей фона для фотографий и иллюстраций. Порядок тематический. Статистику пользователей не собираем.','',
    'RF-DETR выделяет контур предмета. TinyCLIP оценивает фрагменты изображения, поэтому его границы приблизительны. Вручную можно отметить любой предмет из списка. Действия с устройствами разыгрывает сам кот.','']
    for group in groups:
        lines.extend(['## '+group,'','| Объект | Действие | Распознавание |','|---|---|---|'])
        for r in records:
            if r['group']==group:lines.append('| '+r['label']+' | '+names[r['action']]+' | '+('RF-DETR' if r['kind']<100 else 'TinyCLIP')+' |')
        lines.append('')
    (here.parent/'Docs/Objects.md').write_text('\n'.join(lines))
    (here/'objects.json').write_text(json.dumps(records,ensure_ascii=False,indent=1))
    print(len(records),extra-101)
