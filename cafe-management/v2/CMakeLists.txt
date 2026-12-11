cmake_minimum_required(VERSION 3.16)
project(CafeManagement CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(MSVC)
  add_compile_options(/W4)
else()
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

add_library(cafe src/cafe.cpp)
target_include_directories(cafe PUBLIC src)

add_executable(cafe_app src/main.cpp)
target_link_libraries(cafe_app PRIVATE cafe)

enable_testing()
add_executable(cafe_tests tests/test_cafe.cpp)
target_link_libraries(cafe_tests PRIVATE cafe)
add_test(NAME cafe_tests COMMAND cafe_tests)
