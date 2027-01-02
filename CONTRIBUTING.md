# Contributing / Как помочь

## English

Teachers do not need to understand the code to give feedback: [use the teacher feedback form](https://github.com/Plushaa/lesson-pack-ru/issues/new?template=teacher-feedback.md) or read [the short instructions](USER_FEEDBACK.md#how-to-leave-feedback).

Found a wrong answer, unclear explanation or formatting problem? [Open an issue](https://github.com/Plushaa/lesson-pack-ru/issues/new/choose). Report the release, exact step, expected result and actual result. A slide or task number is more useful than a large archive. Use synthetic data, not student records, API keys, private messages, or textbook pages you cannot share.

To contribute code or teaching content:

1. Create a branch from `main`; retain the existing skill entry point and schema compatibility.
2. Run the tests below.
3. For lesson changes, independently solve the exercises and inspect the rendered student and teacher materials.
4. Describe one reproducible improvement in the pull request.

Improvements to Russian and English materials, messages and international teaching examples are welcome. Both language profiles have native templates; test any additional locale instead of treating free-text support as complete localization.

## Русский

Преподавателям не нужно разбираться в коде: [форма обратной связи](https://github.com/Plushaa/lesson-pack-ru/issues/new?template=teacher-feedback.md) и [пошаговая инструкция](USER_FEEDBACK.md#как-оставить-обратную-связь).

Нашли ошибку в ответе, нечитаемый слайд или расхождение между тетрадью и ключом? [Откройте issue](https://github.com/Plushaa/lesson-pack-ru/issues/new/choose). Укажите версию, шаг воспроизведения, ожидаемый и фактический результат. Номер задания или слайда помогает больше, чем большой архив. Не прикладывайте личные данные учеников, приватную переписку и чужие учебники.

Создайте ветку от `main`, сохраните совместимость, выполните тесты. При изменении урока решите задания отдельно и просмотрите готовые материалы. В pull request опишите конкретное проверяемое улучшение. Помощь с улучшением русских и английских шаблонов, а также с дополнительными примерами приветствуется.

## Tests / Проверки

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Adding an external component? Keep its attribution and license separate; do not copy material whose rights are unclear. No registration or analytics is required to use the local scripts.
