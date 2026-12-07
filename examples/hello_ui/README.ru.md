# hello_ui

*[In English: README.md](README.md)*

Программа [dgx-ui](https://github.com/jef-sure/esp32-component-dgx-ui) на плате jef-sure/boards: одна страница — часы
времени от старта — на дисплее платы и с её тачем. Страница — `main/home.json`, её оформление — `main/night.json`; при
сборке обе становятся кодом на C, а правит их конструктор страниц на странице «страницы» редактора boards.
`board_dgx_ui_run()` из `boards_dgx_ui.h` крутит цикл dgx-ui на плате. Компоненты берутся из реестра.

```sh
idf.py reconfigure
python3 managed_components/jef-sure__boards/tools/board_select.py host --as cyd_s028r .   # или другая плата из README
idf.py build && build/host_cyd_s028r/hello_ui.elf
```

Первой собирается программа на компьютере — окно с дисплеем платы. `idf.py --preset cyd_s028r build flash monitor`
собирает и прошивает саму плату.

- Сделанный при сборке `home.h` объявляет `clock_tick`, обработчик, который называет страница, и компилятор сверяет с ним `main.c`.
- Шрифт DGX делает при сборке из DejaVu Sans машины, на которой идёт сборка:
  `sudo apt install libfreetype-dev pkg-config fontconfig fonts-dejavu-core` в Debian и Ubuntu.
- `sdkconfig.defaults` задаёт тик в 1 мс: цикл dgx-ui ждёт тик, пока виджет просит время.
