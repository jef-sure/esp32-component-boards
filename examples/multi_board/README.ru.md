# multi_board

*[In English: README.md](README.md)*

Одна программа, собранная для двух плат с разными чипами, у каждой свои умолчания и своя папка сборки. См.
[choosing-a-board.md](../../docs/ru/choosing-a-board.md#несколько-плат).

```sh
python3 ../../tools/board_select.py cyd_s028r jc8012p4a1c .
idf.py build                          # ESP-IDF 6: текущая плата, первая названная, в build/cyd_s028r
idf.py --preset jc8012p4a1c build     # другая, в build/jc8012p4a1c
```

`board_select.py` пишет `sdkconfig.defaults.cyd_s028r`, `sdkconfig.defaults.jc8012p4a1c` и `CMakePresets.json`: пресет
для каждой платы в порядке, в каком их назвали, и `default` для текущей; `board_select.py --current jc8012p4a1c .`
делает текущей другую. ESP-IDF 5 пресеты не читает:

```sh
idf.py -B build/cyd_s028r -D SDKCONFIG=sdkconfig.cyd_s028r -D BOARD=cyd_s028r build
idf.py -B build/jc8012p4a1c -D SDKCONFIG=sdkconfig.jc8012p4a1c -D BOARD=jc8012p4a1c build
```

Свой проект эти файлы коммитит, чтобы свежий клон прочёл их до того, как скачается компонент; этот пример — нет, чтобы
они не устаревали рядом с каталогом, и CI пишет их перед сборкой.
