idf_component_register(SRCS "main.c")
# the appearance and the page, made C when the program is built; the made home.h declares clock_tick, the handler the
# page names
dgx_ui_appearance(night.json)
dgx_ui_tree(home.json APPEARANCE night.json)
# the font of the clock, made by DGX at build time of DejaVu Sans of the build machine: its digits and the colon
dgx_font_need(time SIZE 48px BITS 4 POSTSCRIPT DejaVuSans LETTERS "0123456789:")
