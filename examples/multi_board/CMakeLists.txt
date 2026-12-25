# One program for several boards: board_select.py writes sdkconfig.defaults.<board> for each and CMakePresets.json,
# and each board builds in a directory of its own with its own sdkconfig and lock of the components:
#
#     python3 ../../tools/board_select.py cyd_s028r jc8012p4a1c .
#     idf.py build                                 # ESP-IDF 6: the preset default, the current board
#     idf.py --preset jc8012p4a1c build            # another
#     idf.py -B build/cyd_s028r -D SDKCONFIG=sdkconfig.cyd_s028r -D BOARD=cyd_s028r build   # ESP-IDF 5
#
# Nothing here names a board. A -D SDKCONFIG_DEFAULTS=... on the command line wins over the files.
cmake_minimum_required(VERSION 3.22)
# BOARD=<board>, which the preset of a board sets, builds with sdkconfig.defaults.<board> that board_select.py writes,
# then with the program's own sdkconfig.defaults when it has one. A -D SDKCONFIG_DEFAULTS=... on the command line wins.
set(BOARD "" CACHE STRING "a board of this project: its file sdkconfig.defaults.<board>")
if(NOT SDKCONFIG_DEFAULTS AND BOARD)
    if(NOT EXISTS ${CMAKE_CURRENT_LIST_DIR}/sdkconfig.defaults.${BOARD})
        message(FATAL_ERROR "no sdkconfig.defaults.${BOARD} here: run board_select.py ${BOARD} . of jef-sure/boards")
    endif()
    # the file of the board names its target; set-target asks another into the build directory of this board
    file(STRINGS ${CMAKE_CURRENT_LIST_DIR}/sdkconfig.defaults.${BOARD} _boards_target REGEX "^CONFIG_IDF_TARGET=")
    string(REGEX REPLACE "^CONFIG_IDF_TARGET=\"(.*)\"$" "\\1" _boards_target "${_boards_target}")
    if(IDF_TARGET AND _boards_target AND NOT IDF_TARGET STREQUAL _boards_target)
        message(FATAL_ERROR "${BOARD} is built for ${_boards_target}, and this configuration is for ${IDF_TARGET}: a board builds by "
                            "its own preset, idf.py --preset <board> build, or in VS Code ESP-IDF: Select Project Configuration. "
                            "set-target, or -D BOARD with the preset of another board, chooses no board.")
    endif()
    set(SDKCONFIG_DEFAULTS "sdkconfig.defaults.${BOARD}")
    # the settings of the radio of the board, when the program turns it on: CONFIG_BOARD_RADIO=y in the sdkconfig of the
    # board, or, before there is one, in sdkconfig.defaults; while it is off no Kconfig knows them
    if(EXISTS ${CMAKE_CURRENT_LIST_DIR}/sdkconfig.defaults.${BOARD}.radio)
        set(_boards_radio "")
        foreach(_boards_file sdkconfig.${BOARD} sdkconfig.defaults)
            if(NOT _boards_radio AND EXISTS ${CMAKE_CURRENT_LIST_DIR}/${_boards_file})
                file(STRINGS ${CMAKE_CURRENT_LIST_DIR}/${_boards_file} _boards_radio REGEX "^(# )?CONFIG_BOARD_RADIO[= ]")
            endif()
        endforeach()
        if(_boards_radio MATCHES "^CONFIG_BOARD_RADIO=y")
            list(APPEND SDKCONFIG_DEFAULTS "sdkconfig.defaults.${BOARD}.radio")
            # a lock of its own: the component manager solves its rules again only for a lock it has not seen
            set(_boards_lock ".radio")
        endif()
        # the component manager solves a new lock by the configuration of the build before, which has the radio as it was:
        # with the radio turned on or off since, that configuration goes, and the new state is solved
        if(EXISTS ${CMAKE_BINARY_DIR}/config/sdkconfig.json)
            file(STRINGS ${CMAKE_BINARY_DIR}/config/sdkconfig.json _boards_was REGEX "\"BOARD_RADIO\": ")
            if((_boards_was MATCHES "true" AND NOT _boards_lock) OR (_boards_was MATCHES "false" AND _boards_lock))
                file(REMOVE ${CMAKE_BINARY_DIR}/config/sdkconfig.json)
            endif()
        endif()
    endif()
    if(EXISTS ${CMAKE_CURRENT_LIST_DIR}/sdkconfig.defaults)
        list(APPEND SDKCONFIG_DEFAULTS "sdkconfig.defaults")
    endif()
elseif(NOT BOARD AND NOT SDKCONFIG)
    # no board: its sdkconfig stays in build/, as idf.py checks the target of <project>/sdkconfig while a board has no build
    set(SDKCONFIG ${CMAKE_BINARY_DIR}/sdkconfig)
endif()

# The component this example lies in, taken as a component of the project by its directory: a
# project of its own takes it from the registry instead (main/idf_component.yml:
# jef-sure/boards: "^0.2.11") and has nothing of this. BOARDS_COMPONENT_DIR points elsewhere
# when the example is copied out of the checkout (-D BOARDS_COMPONENT_DIR=/path/to/boards).
if(NOT DEFINED BOARDS_COMPONENT_DIR)
    get_filename_component(BOARDS_COMPONENT_DIR "${CMAKE_CURRENT_LIST_DIR}/../.." ABSOLUTE)
endif()
set(EXTRA_COMPONENT_DIRS "${BOARDS_COMPONENT_DIR}")
# the computer (BOARD=host_<board>, the linux target of ESP-IDF): only main and the component, the drivers of a chip are not there
if(BOARD MATCHES "^host_")
    get_filename_component(_boards_name "${BOARDS_COMPONENT_DIR}" NAME)
    set(COMPONENTS main ${_boards_name})
    # in a shell of ESP-IDF the linker of a chip comes first in PATH: the compiler of the computer looks in /usr/bin first
    set(CMAKE_EXE_LINKER_FLAGS "-B/usr/bin/")
endif()

include($ENV{IDF_PATH}/tools/cmake/project.cmake)
# each board has its lock of the components beside the project, to commit: dependencies.lock.<board>, and with its radio
# on dependencies.lock.<board>.radio
if(BOARD)
    idf_build_set_property(DEPENDENCIES_LOCK ${CMAKE_CURRENT_LIST_DIR}/dependencies.lock.${BOARD}${_boards_lock})
endif()
project(multi_board)
