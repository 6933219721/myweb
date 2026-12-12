// Cafe Management v2: the console program. All rules live in cafe.cpp.
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <string>

#include "cafe.hpp"

using namespace cafe;

namespace {

const std::string kMenuFile = "menu.txt";
const std::string kBookingFile = "booking.txt";
const std::string kPointsFile = "points.txt";

// Reads one full line, so names like "Mango Smoothie" work. Returns false at end of input.
bool ask(const std::string& prompt, std::string& answer) {
    std::cout << prompt;
    if (!std::getline(std::cin, answer)) return false;
    answer = trim(answer);
    return true;
}

// Keeps asking until the answer is a whole number between lo and hi.
bool askInt(const std::string& prompt, int lo, int hi, int& value) {
    std::string text;
    while (ask(prompt, text)) {
        auto n = parseInt(text);
        if (n && *n >= lo && *n <= hi) {
            value = *n;
            return true;
        }
        std::cout << "Please enter a number from " << lo << " to " << hi << ".\n";
    }
    return false;
}

std::vector<MenuItem> loadMenu() {
    std::ifstream in(kMenuFile);
    if (!in) {
        std::cout << "Cannot open " << kMenuFile << ". Is it in the same folder as the program?\n";
        return {};
    }
    return parseMenu(in);
}

std::map<std::string, int> loadPoints() {
    std::map<std::string, int> points;
    std::ifstream in(kPointsFile);
    std::string line;
    while (std::getline(in, line)) {
        size_t tab = line.rfind('\t');
        if (tab == std::string::npos) continue;
        if (auto n = parseInt(line.substr(tab + 1))) points[toLower(trim(line.substr(0, tab)))] = *n;
    }
    return points;
}

void savePoints(const std::map<std::string, int>& points) {
    std::ofstream out(kPointsFile);
    for (const auto& [name, n] : points) out << name << '\t' << n << '\n';
}

void makeBooking() {
    Booking b;
    if (!ask("Customer's name: ", b.name)) return;
    if (!askInt("Number of customers (1-" + std::to_string(kMaxPeople) + "): ", 1, kMaxPeople, b.people)) return;
    while (ask("Time (e.g. 15:00): ", b.time)) {
        std::string error = validateBooking(b);
        if (error.empty()) break;
        std::cout << error << '\n';
        if (trim(b.name).empty()) return;
    }
    if (!validateBooking(b).empty()) return;

    bool isNew;
    {
        std::ifstream check(kBookingFile);
        isNew = !check || check.peek() == std::ifstream::traits_type::eof();
    }
    std::ofstream out(kBookingFile, std::ios::app);
    writeBooking(out, b, isNew);
    std::cout << "Booked: " << trim(b.name) << ", " << b.people << " people at "
              << normalizeTime(b.time).value() << ".\n";
}

void checkBooking() {
    std::string name;
    if (!ask("Customer's name: ", name)) return;
    std::ifstream in(kBookingFile);
    auto found = findBookings(parseBookings(in), name);
    if (found.empty()) {
        std::cout << "No booking found for \"" << name << "\".\n";
        return;
    }
    std::cout << "Found " << found.size() << " booking(s):\n";
    for (const auto& b : found) std::cout << "  " << b.name << "\t" << b.people << " people\t" << b.time << '\n';
}

void showMenu(const std::vector<MenuItem>& menu) {
    std::string current;
    for (const auto& item : menu) {
        if (item.category != current) {
            current = item.category;
            std::cout << "\n[" << current << "]\n";
        }
        std::cout << "  " << std::left << std::setw(24) << item.name << std::fixed << std::setprecision(2)
                  << item.price << " Baht\n";
    }
}

void order(const std::vector<MenuItem>& menu) {
    std::string customer;
    if (!ask("Customer's name (for points): ", customer)) return;
    int count = 0;
    if (!askInt("How many different items? (1-20): ", 1, 20, count)) return;

    std::vector<OrderLine> lines;
    for (int i = 0; i < count; ++i) {
        std::string name;
        std::optional<MenuItem> item;
        while (!item) {
            if (!ask("Item " + std::to_string(i + 1) + " name: ", name)) return;
            item = findItem(menu, name);
            if (!item) std::cout << "\"" << name << "\" is not on the menu. Try again (option 3 shows the menu).\n";
        }
        int qty = 0;
        if (!askInt("Quantity (1-" + std::to_string(kMaxQuantity) + "): ", 1, kMaxQuantity, qty)) return;
        lines.push_back({*item, qty});
    }

    auto points = loadPoints();
    std::string key = toLower(customer);
    int before = points[key];
    double total = totalAfterDiscount(lines, before);
    std::cout << std::fixed << std::setprecision(2) << "Subtotal: " << subtotal(lines) << " Baht\n";
    if (total < subtotal(lines)) std::cout << "Member discount 20% applied!\n";
    std::cout << "Total: " << total << " Baht\n";

    points[key] = before + itemsIn(lines);
    savePoints(points);
    std::cout << "Points: " << points[key] << "\n";
}

}  // namespace

int main() {
    auto menu = loadMenu();
    while (true) {
        std::cout << "\n******** Cafe Management Program ********\n"
                     "1. Make a booking\n2. Check booking\n3. View menu\n4. Order drinks or bakery\n5. Exit\n";
        int choice = 0;
        if (!askInt("What do you want to do? (1-5): ", 1, 5, choice)) break;
        if (choice == 1) makeBooking();
        else if (choice == 2) checkBooking();
        else if (choice == 3) showMenu(menu);
        else if (choice == 4) order(menu);
        else break;
    }
    std::cout << "Thank you for using our service!\n";
    return 0;
}
