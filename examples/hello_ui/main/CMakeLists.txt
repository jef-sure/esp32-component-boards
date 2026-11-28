idf_component_register(SRCS "main.c")
# the appearance and the page, made C when the program is built; program.h declares for the made C the font and the
# handler the page names
dgx_ui_appearance(night.json HEADERS program.h)
dgx_ui_tree(home.json APPEARANCE night.json HEADERS program.h)
# the font of the clock, made by DGX at build time of DejaVu Sans of the build machine: its digits and the colon
dgx_font_need(time SIZE 48px BITS 4 POSTSCRIPT DejaVuSans LETTERS "0123456789:")
