# The primary display of the board chosen, as shown, for the CMake of a program: BOARD_PIXELS (width height)
# and BOARD_MM (width height in millimetres, 0 0 when the data has no size), empty for a board with no pixel
# display. ESP-IDF includes this file after it reads the configuration, so main/CMakeLists.txt sees them; the
# early expansion of the requirements does not include it, and there they are empty.
# The numbers are in boards/<board>/display.cmake, made by tools/boards_gen.py, here or in components/local-boards;
# those of the computer in its sdkconfig.
file(GLOB _boards_displays "${COMPONENT_DIR}/boards/*/display.cmake" "${PROJECT_DIR}/components/local-boards/boards/*/display.cmake")
foreach(_boards_display ${_boards_displays})
    get_filename_component(_boards_dir "${_boards_display}" DIRECTORY)
    get_filename_component(_boards_name "${_boards_dir}" NAME)
    string(TOUPPER "${_boards_name}" _boards_upper)
    if(CONFIG_BOARD_${_boards_upper})
        include("${_boards_display}")
    endif()
endforeach()
# the computer: the window, which board_select.py makes as large as the display of the board it shows
if(CONFIG_BOARD_SELECT_HOST)
    set(BOARD_PIXELS ${CONFIG_BOARD_HOST_WIDTH} ${CONFIG_BOARD_HOST_HEIGHT})
    set(BOARD_MM ${CONFIG_BOARD_HOST_MM_W} ${CONFIG_BOARD_HOST_MM_H})
endif()
unset(_boards_displays)
unset(_boards_display)
unset(_boards_dir)
unset(_boards_name)
unset(_boards_upper)

# DGX makes the fonts and pictures of a program for the display that dgx_fonts_board() of its project_include.cmake
# declares: with DGX in the project the primary display above is declared, without MM when the data has no size. A
# declaration of the program must give the same numbers. The component requires DGX for a pixel display, so ESP-IDF
# has included the project_include.cmake of DGX before this one.
if(BOARD_PIXELS AND COMMAND dgx_fonts_board)
    if(BOARD_MM STREQUAL "0;0")
        dgx_fonts_board(PIXELS ${BOARD_PIXELS})
    else()
        dgx_fonts_board(PIXELS ${BOARD_PIXELS} MM ${BOARD_MM})
    endif()
endif()

# BOARD names the board a build is for (the CMake of a project board_select.py serves, its presets): the configuration
# must have chosen it. A preset of another chip under ESP-IDF 6, an sdkconfig of another board in the build directory
# would otherwise build another board, or none, with no error.
if(BOARD AND DEFINED CONFIG_IDF_TARGET AND EXISTS "${PROJECT_DIR}/sdkconfig.defaults.${BOARD}")
    file(STRINGS "${PROJECT_DIR}/sdkconfig.defaults.${BOARD}" _boards_record LIMIT_COUNT 1)
    string(TOUPPER "${BOARD}" _boards_upper)
    # host_<board> is the computer, which every board it shows chooses alike
    if(BOARD MATCHES "^host_")
        set(_boards_upper "HOST")
    endif()
    if(_boards_record MATCHES "^# board_select.py " AND NOT CONFIG_BOARD_SELECT_${_boards_upper})
        set(_boards_chosen "none")
        get_cmake_property(_boards_variables VARIABLES)
        foreach(_boards_variable ${_boards_variables})
            # a board of the program is chosen by CONFIG_BOARD_SELECT_PROGRAM and its own symbol: the latter names it
            if(_boards_variable MATCHES "^CONFIG_BOARD_SELECT_(.+)$" AND "${${_boards_variable}}" AND NOT _boards_variable STREQUAL "CONFIG_BOARD_SELECT_PROGRAM")
                string(TOLOWER "${CMAKE_MATCH_1}" _boards_chosen)
            endif()
        endforeach()
        # the CMakeLists.txt of the project does not read the defaults of the board, as before board_select.py wrote it so:
        # --again makes it, and carries what was set before the board was chosen. The next configuration has the board
        file(READ "${PROJECT_DIR}/CMakeLists.txt" _boards_cmake)
        string(FIND "${_boards_cmake}" "sdkconfig.defaults.\${BOARD}" _boards_read)
        if(_boards_read EQUAL -1)
            idf_build_get_property(_boards_python PYTHON)
            execute_process(COMMAND "${_boards_python}" "${COMPONENT_DIR}/tools/board_select.py" --again "${PROJECT_DIR}"
                            OUTPUT_VARIABLE _boards_said ERROR_VARIABLE _boards_said OUTPUT_STRIP_TRAILING_WHITESPACE)
            message(STATUS "${_boards_said}")
            file(READ "${PROJECT_DIR}/CMakeLists.txt" _boards_cmake)
            string(FIND "${_boards_cmake}" "sdkconfig.defaults.\${BOARD}" _boards_read)
            if(_boards_read EQUAL -1)
                message(FATAL_ERROR "CMakeLists.txt of the project does not read sdkconfig.defaults.${BOARD}, so the board is not chosen, and it "
                                    "has lines of its own, so it was not changed: add those of ${COMPONENT_DIR}/editor/skeleton/CMakeLists.txt, "
                                    "all but project(), around its own.")
            endif()
            message(FATAL_ERROR "CMakeLists.txt of the project did not read sdkconfig.defaults.${BOARD}, so the board was not chosen. "
                                "It does now: run the same command again.")
        endif()
        file(STRINGS "${PROJECT_DIR}/sdkconfig.defaults.${BOARD}" _boards_target REGEX "^CONFIG_IDF_TARGET=")
        message(FATAL_ERROR "the board ${BOARD} was asked for, but the configuration chose ${_boards_chosen}: this build is for "
                            "${CONFIG_IDF_TARGET}, sdkconfig.defaults.${BOARD} has ${_boards_target}. On ESP-IDF 6 a board builds by its "
                            "preset, idf.py --preset ${BOARD} build; on ESP-IDF 5 by idf.py -B build/${BOARD} -D SDKCONFIG=sdkconfig.${BOARD} "
                            "-D BOARD=${BOARD} build. An sdkconfig of another board in the build directory does the same: remove it.")
    endif()
endif()
unset(_boards_record)
unset(_boards_upper)
unset(_boards_chosen)
unset(_boards_variables)
unset(_boards_variable)
unset(_boards_target)

# No BOARD, while board_select.py made the defaults of boards here: a build of none of them, as the ESP-IDF extension of
# VS Code makes with no project configuration chosen, or idf.py of ESP-IDF 5 without -D BOARD. It would build with no
# board and say nothing.
if(NOT BOARD AND CONFIG_BOARD_SELECT_NONE)
    file(GLOB _boards_defaults "${PROJECT_DIR}/sdkconfig.defaults.*")
    set(_boards_made "")
    foreach(_boards_file ${_boards_defaults})
        file(STRINGS "${_boards_file}" _boards_record LIMIT_COUNT 1)
        if(_boards_record MATCHES "^# board_select.py ")
            get_filename_component(_boards_name "${_boards_file}" EXT)
            string(SUBSTRING "${_boards_name}" 1 -1 _boards_name)
            string(REPLACE "defaults." "" _boards_name "${_boards_name}")
            list(APPEND _boards_made "${_boards_name}")
        endif()
    endforeach()
    if(_boards_made)
        list(JOIN _boards_made ", " _boards_made)
        message(FATAL_ERROR "no board chosen: this build has no BOARD, so it is for none of the boards of the project (${_boards_made}). "
                            "In VS Code choose one: ESP-IDF: Select Project Configuration, or CMake: Select Configure Preset. On ESP-IDF 6 "
                            "idf.py build builds the current board and idf.py --preset <board> build another; on ESP-IDF 5 "
                            "idf.py -B build/<board> -D SDKCONFIG=sdkconfig.<board> -D BOARD=<board> build.")
    endif()
    unset(_boards_defaults)
    unset(_boards_made)
    unset(_boards_file)
    unset(_boards_record)
    unset(_boards_name)
endif()

# The installer of ESP-IDF may name a copy of part of the registry here. The component manager then takes a component
# from the copy whenever a version there fits the range, not the newest of the registry. Said, not changed: the copy is
# there for builds with no network.
if(NOT "$ENV{IDF_COMPONENT_LOCAL_STORAGE_URL}" STREQUAL "")
    message(STATUS "IDF_COMPONENT_LOCAL_STORAGE_URL is $ENV{IDF_COMPONENT_LOCAL_STORAGE_URL}: a lock solved with it takes a "
                   "component from that storage when a version there fits the range, without the registry, so it may be older")
endif()

# CMake Tools of VS Code builds by the presets in the environment of VS Code, which has no ESP-IDF: this configuration
# has it and gives it to the project's .vscode/settings.json, see tools/vscode_env.py
idf_build_get_property(_boards_python PYTHON)
execute_process(COMMAND "${_boards_python}" "${COMPONENT_DIR}/tools/vscode_env.py" "${PROJECT_DIR}"
                RESULT_VARIABLE _boards_status OUTPUT_VARIABLE _boards_said ERROR_VARIABLE _boards_said OUTPUT_STRIP_TRAILING_WHITESPACE)
if(_boards_status)
    message(WARNING "tools/vscode_env.py: ${_boards_said}")
elseif(_boards_said)
    message(STATUS "${_boards_said}")
endif()
# what the configuration editor or menuconfig changed in the sdkconfig of this board goes to every board, see --auto-keep
if(BOARD AND EXISTS "${PROJECT_DIR}/sdkconfig.${BOARD}")
    execute_process(COMMAND "${_boards_python}" "${COMPONENT_DIR}/tools/board_select.py" --auto-keep "${BOARD}" "${PROJECT_DIR}"
                    RESULT_VARIABLE _boards_status OUTPUT_VARIABLE _boards_said ERROR_VARIABLE _boards_said OUTPUT_STRIP_TRAILING_WHITESPACE)
    if(_boards_status)
        message(WARNING "tools/board_select.py --auto-keep: ${_boards_said}")
    elseif(_boards_said)
        message(STATUS "${_boards_said}")
    endif()
endif()
unset(_boards_python)
unset(_boards_status)
unset(_boards_said)
