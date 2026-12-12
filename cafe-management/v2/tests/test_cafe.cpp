// Unit tests for Cafe Management v2. No test library needed: build and run, it exits 1 on any failure.
// Each "BUG n" test reproduces a bug found in the v1 program and proves it is fixed.
#include <cmath>
#include <functional>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

#include "../src/cafe.hpp"

using namespace cafe;

static int failures = 0, checks = 0;

#define CHECK(cond)                                                                    \
    do {                                                                               \
        ++checks;                                                                      \
        if (!(cond)) {                                                                 \
            ++failures;                                                                \
            std::cerr << "  FAIL " << __FILE__ << ":" << __LINE__ << "  " #cond "\n"; \
        }                                                                              \
    } while (0)

static bool near(double a, double b) { return std::fabs(a - b) < 1e-9; }

static const char* kMenu =
    "[Coffee]\n"
    "Espresso\t35\n"
    "Latte\t85\n"
    "\n"
    "[Tea]\n"
    "HojichaGreenTea\t100\n"
    "BlackTea\t55\t\n"  // trailing tab, as in the real menu.txt
    "[Smoothies&Juices]\n"
    "Mango Smoothie\t95\n"
    "Matcha Latte Special\t85.50\n";

static std::vector<MenuItem> menu() {
    std::istringstream in(kMenu);
    return parseMenu(in);
}

// The exact contents of the booking.txt that v1 wrote.
static const char* kV1Bookings =
    "Name\t\tNumber of customers\tTime\n"
    "Moodaeng\t\t2\t16.30\n"
    "Name\t\tNumber of customers\tTime\n"
    "Mint\t\t3\t15.00\n"
    "Name\t\tNumber of customers\tTime\n"
    "Kitty\t\t4\t11.00\n"
    "Name\t\tNumber of customers\tTime\n"
    "Minmin\t\t4\t10.45\n";

static std::vector<Booking> v1Bookings() {
    std::istringstream in(kV1Bookings);
    return parseBookings(in);
}

static void bug1_search_matches_exact_name_only() {
    auto all = v1Bookings();
    CHECK(findBookings(all, "Min").empty());  // v1 returned Mint's booking
    auto minmin = findBookings(all, "Minmin");
    CHECK(minmin.size() == 1);
    CHECK(minmin.size() == 1 && minmin[0].people == 4 && minmin[0].time == "10:45");
    CHECK(findBookings(all, "  mint ").size() == 1);  // case and spaces do not matter
}

static void bug2_names_with_spaces() {
    auto m = menu();
    auto item = findItem(m, "Mango Smoothie");  // v1's `cin >> item` read only "Mango"
    CHECK(item.has_value());
    CHECK(item && near(item->price, 95));
    CHECK(findItem(m, "mango   smoothie").has_value());
    CHECK(findItem(m, "hojicha green tea").has_value());

    std::stringstream file;
    writeBooking(file, {"Mew Suda", 2, "18:00"}, true);
    auto back = parseBookings(file);
    CHECK(back.size() == 1 && back[0].name == "Mew Suda");
}

static void bug3_quantity_and_people_must_be_positive() {
    CHECK(!validateBooking({"Mint", 0, "15:00"}).empty());
    CHECK(!validateBooking({"Mint", -2, "15:00"}).empty());
    CHECK(!validateBooking({"Mint", kMaxPeople + 1, "15:00"}).empty());
    CHECK(validateBooking({"Mint", 3, "15:00"}).empty());
    // the console only accepts quantities 1..kMaxQuantity; totals are never negative
    auto m = menu();
    std::vector<OrderLine> order{{*findItem(m, "Latte"), 1}};
    CHECK(totalAfterDiscount(order, 0) > 0);
}

static void bug4_decimal_prices() {
    auto item = findItem(menu(), "Matcha Latte Special");
    CHECK(item.has_value());
    CHECK(item && near(item->price, 85.50));  // v1 read the '.' as a digit and got 8548
}

static void bug5_points_count_across_orders() {
    auto m = menu();
    std::vector<OrderLine> five{{*findItem(m, "Espresso"), 5}};
    CHECK(near(totalAfterDiscount(five, 0), 175));        // 5 items, no discount yet
    CHECK(near(totalAfterDiscount(five, 15), 175 * 0.8)); // 15 saved + 5 now = 20, discount
    CHECK(itemsIn(five) == 5);
}

static void bug6_header_written_once_and_old_files_still_read() {
    std::stringstream file;
    writeBooking(file, {"Mint", 3, "15.00"}, true);
    writeBooking(file, {"Kitty", 4, "11:00"}, false);
    std::string text = file.str();
    size_t first = text.find("Name\t"), second = text.find("Name\t", first + 1);
    CHECK(first == 0 && second == std::string::npos);
    CHECK(parseBookings(file).size() == 2);
    CHECK(v1Bookings().size() == 4);  // files written by v1 still load
}

static void bug7_text_where_a_number_is_expected() {
    CHECK(!parseInt("abc"));
    CHECK(!parseInt(""));
    CHECK(!parseInt("3.5"));
    CHECK(!parseInt("2 people"));
    CHECK(parseInt(" 4 ") == 4);
    CHECK(parseInt("-1") == -1);  // parsed, then rejected by the range check
}

static void time_formats() {
    CHECK(normalizeTime("15.00") == std::string("15:00"));
    CHECK(normalizeTime("9:30") == std::string("09:30"));
    CHECK(!normalizeTime("25:00"));
    CHECK(!normalizeTime("12:7"));
    CHECK(!normalizeTime("noon"));
}

static void menu_parsing() {
    auto m = menu();
    CHECK(m.size() == 6);
    CHECK(m[0].category == "Coffee" && m[2].category == "Tea");
    auto tea = findItem(m, "BlackTea");
    CHECK(tea && near(tea->price, 55));  // trailing tab ignored
    CHECK(!findItem(m, "").has_value());
    CHECK(!findItem(m, "Pizza").has_value());
}

int main() {
    std::vector<std::pair<const char*, std::function<void()>>> tests = {
        {"BUG 1  search matches the exact name only", bug1_search_matches_exact_name_only},
        {"BUG 2  names with spaces", bug2_names_with_spaces},
        {"BUG 3  people and quantity must be positive", bug3_quantity_and_people_must_be_positive},
        {"BUG 4  decimal prices", bug4_decimal_prices},
        {"BUG 5  points count across orders", bug5_points_count_across_orders},
        {"BUG 6  header written once, old files still read", bug6_header_written_once_and_old_files_still_read},
        {"BUG 7  text where a number is expected", bug7_text_where_a_number_is_expected},
        {"time formats", time_formats},
        {"menu parsing", menu_parsing},
    };
    for (auto& [name, fn] : tests) {
        int before = failures;
        fn();
        std::cout << (failures == before ? "PASS  " : "FAIL  ") << name << '\n';
    }
    std::cout << "\n" << checks - failures << "/" << checks << " checks passed\n";
    return failures == 0 ? 0 : 1;
}
