# Помочь проекту / Contributing

Нашли ошибку в ответе, нечитаемый слайд или расхождение между тетрадью и ключом? [Откройте issue](https://github.com/Plushaa/lesson-pack-ru/issues/new/choose). Достаточно номера выпуска, шага воспроизведения, ожидаемого и фактического результата. Номер задания или слайда помогает больше, чем большой архив. Личные данные учеников и страницы чужих учебников не прикладывайте. Не нужно публиковать переписку с моделью.

A useful report identifies the release, reproduction steps and expected versus actual output. A tiny synthetic example is preferable to a real classroom file. Please do not include personal data, access tokens or third-party material you cannot share.

For changes: start a branch, keep the existing skill entry point and schema compatibility, run the tests below, then describe one concrete improvement in the pull request. For content changes, solve the new tasks independently and inspect both the student and teacher versions.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Adding an external component? Keep its attribution and license separate; do not copy material whose rights are unclear. No registration or analytics is required to use the local scripts.
