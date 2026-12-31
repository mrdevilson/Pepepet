# Зрение Pepepet для статичных обоев

Эти заметки сравнивают модели для локального анализа обоев, включая возможную коммерческую поставку. В локальную Mac-сборку входят экспортированные RF-DETR-Seg Nano, TinyCLIP и Depth Anything V2 Small. Точные ревизии и контрольные суммы находятся в Vision/models.py, описание конвертации и атрибуция в Vision/Notices.txt. Остальные модели перечислены для сравнения.

## С чего начать

Сначала проверить, может ли кот уверенно расположиться на столе. Для этого взять RF-DETR-Seg Nano, выбрать маску стола и искать внутри неё достаточно длинную границу столешницы с местом для лап и головы. Отбрасывать линии на ножках, в тени и возле края кадра. При сомнении пропустить прыжок или дать пользователю отметить поверхность. Для спортзала отдельно проверить TinyCLIP с заранее вычисленными текстовыми векторами категорий. При слабом совпадении использовать обычные реакции.

Модели запускать только при изменении файла, кадрирования или монитора. Хранить координаты опор и оценки уверенности в кеше с версией модели. На Mac сейчас выводятся готовые кадры, поэтому привязывать к опоре нужно точку контакта лап в текущей позе, а не край прозрачного окна.

## Веса и код

Размеры ниже относятся к одному опубликованному файлу весов, без дублей, библиотек и временной памяти. Это данные репозиториев, а не результаты замера производительности.

| Кандидат | Что умеет | Условия и источник |
|---|---|---|
| [RF-DETR-Seg Nano, 134 МБ](https://huggingface.co/Roboflow/rf-detr-seg-nano/tree/main) | [80 классов COCO](https://huggingface.co/Roboflow/rf-detr-seg-nano/blob/main/config.json), в том числе dining table, couch, bed, chair. Маска охватывает весь объект. | Для этого сегментатора и основного пакета Roboflow прямо разрешает коммерческое распространение под [Apache-2.0](https://github.com/roboflow/rf-detr#license). Проверять условия заново при замене варианта. |
| [TinyCLIP ViT-8M/16 Text-3M YFCC15M, 93,8 МБ](https://huggingface.co/wkcn/TinyCLIP-ViT-8M-16-Text-3M-YFCC15M/tree/main) | Ранжирование текстовых описаний сцены. Для фиксированного списка можно оставить в приложении только зрительный энкодер, проекцию и векторы описаний. | Веса помечены MIT. [Код Microsoft](https://github.com/microsoft/Cream/blob/main/TinyCLIP/LICENSE) под MIT, в файле перечислены сторонние компоненты. |
| [Depth Anything V2 Small, 99,2 МБ](https://huggingface.co/depth-anything/Depth-Anything-V2-Small/tree/main) | Относительная глубина. Проверить при ошибках с перекрытиями и перспективой. | [Small и код под Apache-2.0](https://github.com/DepthAnything/Depth-Anything-V2#license). Base, Large и Giant под CC BY-NC 4.0, для платной версии исключить. |
| [Places365 ResNet18](https://github.com/CSAILVision/places365#acknowledgements-and-license) | Фиксированные [классы сцен](https://github.com/CSAILVision/places365/blob/master/categories_places365.txt), включая gymnasium/indoor и martial_arts_gym. | Код MIT, готовые Places-CNN под CC BY. Указать авторство и ссылку на исследование. В README не указана версия CC BY. Уточнить её для выбранного файла до релиза. |
| [YOLOS-Tiny, 26 МБ](https://huggingface.co/hustvl/yolos-tiny/tree/main) | Рамки объектов, без масок. | У [карточки Hugging Face](https://huggingface.co/hustvl/yolos-tiny) Apache-2.0, её написала команда HF. [Исходный код](https://github.com/hustvl/YOLOS/blob/main/LICENSE) MIT. Проверить происхождение прав на конкретные веса перед поставкой. |
| [SAM 2.1 Hiera Tiny, 156 МБ](https://huggingface.co/facebook/sam2.1-hiera-tiny/tree/main) | Маска по подсказке, например по клику хозяина кота. | [Веса под Apache-2.0](https://github.com/facebookresearch/sam2#license). У опциональной постобработки отдельная лицензия. |
| [SigLIP Base Patch16 224, 813 МБ](https://huggingface.co/google/siglip-base-patch16-224/tree/main) | Запасной вариант для сравнения качества классификации сцен. | [Модель Google](https://huggingface.co/google/siglip-base-patch16-224) под Apache-2.0. |
| [Florence-2-base, 463 МБ](https://huggingface.co/microsoft/Florence-2-base/tree/main) | Описания и локализация объектов. | [Лицензия Microsoft](https://huggingface.co/microsoft/Florence-2-base/blob/main/LICENSE) MIT. |

## Исключить из закрытой сборки на текущих условиях

- [Apple MobileCLIP](https://github.com/apple/ml-mobileclip/blob/main/LICENSE_MODELS). Для весов установлены исследовательские условия, исключающие коммерческую разработку. Разрешение для кода не покрывает веса.
- [NVIDIA SegFormer](https://github.com/NVlabs/SegFormer#license). Условия для исследований и оценки. [Модель B0 ADE](https://huggingface.co/nvidia/segformer-b0-finetuned-ade-512-512#license) ссылается на лицензию проекта.
- [Ultralytics YOLO](https://www.ultralytics.com/license). Продажи как таковые не запрещены AGPL. Для нашего способа включения в закрытое приложение разработчик предлагает Enterprise. Это не относится ко всем реализациям YOLO.
- [Mask2Former Swin Tiny ADE](https://huggingface.co/facebook/mask2former-swin-tiny-ade-semantic). В карточке весов указано other. Условий [для кода](https://github.com/facebookresearch/Mask2Former#license) недостаточно, чтобы подтвердить право на поставку этих весов.

## Перед поставкой

1. Зафиксировать репозиторий, ревизию, файл, контрольную сумму, источник лицензии и все преобразования каждого включённого компонента. Проверить условия отдельно для весов, кода, токенизатора, обёрток и бинарных зависимостей.
2. Для [MIT](https://github.com/microsoft/Cream/blob/main/TinyCLIP/LICENSE) вложить уведомление об авторских правах и текст лицензии. Для [Apache-2.0, раздел 4](https://www.apache.org/licenses/LICENSE-2.0#redistribution) вложить лицензию, сохранить применимые уведомления и атрибуцию NOTICE при наличии, отметить изменения файлов, в том числе экспорт и квантизацию. Не полагаться только на ссылку в README.
3. Проверить выбранную сборку среды исполнения. [ONNX Runtime](https://github.com/microsoft/onnxruntime#license) под MIT, [OpenCV с 4.5.0](https://opencv.org/license/) под Apache-2.0. Проверить и сторонние библиотеки. Экспорт трёх моделей проверен на CPU в ONNX Runtime отдельно от Unity.
4. На фотографиях, рисунках и абстрактных фонах замерить долю удачных посадок, частоту ложных действий на пустых фонах, время первого анализа, пик памяти и размер дистрибутива. Сравнить результаты с глубиной и без неё.
