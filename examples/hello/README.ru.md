# hello

*[In English: README.md](README.md)*

Программа из [начала работы](../../docs/ru/getting-started.md): называет плату, её дисплей, тач и кнопку и заливает
дисплей белым с синей полосой сверху. Компонент берётся из реестра.

```sh
idf.py reconfigure
python3 managed_components/jef-sure__boards/tools/board_select.py cyd_s028r .   # или другая плата из README
idf.py build flash monitor
```

ESP-IDF 5 не читает пресеты, которые пишет вторая команда:
`idf.py -B build/cyd_s028r -D SDKCONFIG=sdkconfig.cyd_s028r -D BOARD=cyd_s028r build flash monitor`.
