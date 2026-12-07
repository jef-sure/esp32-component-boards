# LVGL на выбранной плате

*[In English: README.md](README.md)*

`boards` настраивает дисплей и сенсорную панель,
[DGX-LVGL](https://components.espressif.com/components/jef-sure/dgx-lvgl) подключает их к LVGL, а `main.c` не называет
ни одной платы.

```sh
python3 ../../tools/board_select.py cyd_s028r .      # или jc1060p470c, jc8012p4a1c, jc4827w543c
idf.py build flash monitor
```

Программа рисует одну кнопку посреди экрана и считает нажатия. Ещё одна названная плата становится текущей и
собирается в `build/<плата>`.

DGX-LVGL работает только с 16-битными экранами. У 10,1-дюймовой JC8012P4A1C тача нет, пока программа не встроит
прошивку её панели, см. [docs/ru/touch-firmware.md](../../docs/ru/touch-firmware.md).
