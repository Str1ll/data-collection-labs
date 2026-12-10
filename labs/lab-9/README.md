# Лабораторная работа № 9. Разведочный анализ изображений

Заикин Роман, ЕТ-213. Проведён EDA пяти фотографий, анализ метаданных и поиск дубликатов по MD5 и aHash. Создана демонстрационная COCO-разметка: центральные рамки не являются точной ручной разметкой.

## Запуск

Установите библиотеки: `pip install numpy pandas matplotlib opencv-python requests jupyter`. Откройте `notebook.ipynb` в Jupyter или Colab и выполните ячейки по порядку. Исходные изображения скачиваются с Wikimedia Commons в `lab_images/`, их страницы и лицензии приведены ниже.

## Источники изображений

- [Яблоко](https://commons.wikimedia.org/wiki/File:Red-apple.jpg): Plismo, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
- [Банан](https://commons.wikimedia.org/wiki/File:Banana-Single.jpg): Evan-Amos, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
- [Апельсин](https://commons.wikimedia.org/wiki/File:Orange-Fruit-Pieces.jpg): Evan-Amos, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
- [Груша](https://commons.wikimedia.org/wiki/File:Pear_fruit.jpg): Dusan Bicanski, public domain.
- [Томат](https://commons.wikimedia.org/wiki/File:Tomato_(1).jpg): Renee Comet, public domain.

Изображения уменьшены для анализа; `apple_copy.jpg` — перекодированная копия яблока для проверки aHash.
