// Cafe Management v2: the logic, kept separate from the console so it can be tested.
#pragma once

#include <iosfwd>
#include <optional>
#include <string>
#include <vector>

namespace cafe {

struct MenuItem {
    std::string category;
    std::string name;
    double price = 0.0;
};

struct Booking {
    std::string name;
    int people = 0;
    std::string time;  // always stored as HH:MM
};

struct OrderLine {
    MenuItem item;
    int quantity = 0;
};

// ---------- text helpers ----------
std::string trim(const std::string& s);
std::string toLower(std::string s);

// Reads a whole number from a line of text. Rejects "abc", "3.5", "" and "7 people".
std::optional<int> parseInt(const std::string& text);

// Accepts "15.00", "15:00", "9:30", "09.30". Returns "HH:MM", or nothing if invalid.
std::optional<std::string> normalizeTime(const std::string& text);

// ---------- menu ----------
// Format: "[Category]" lines, then "Item name<TAB>price". Names may contain spaces,
// prices may have decimals, trailing tabs and blank lines are ignored.
std::vector<MenuItem> parseMenu(std::istream& in);

// Case-insensitive, ignores extra spaces: "mango smoothie" finds "Mango Smoothie".
std::optional<MenuItem> findItem(const std::vector<MenuItem>& menu, const std::string& name);

// ---------- bookings ----------
constexpr int kMaxPeople = 20;

// Returns an error message, or an empty string if the booking is valid.
std::string validateBooking(const Booking& b);

// Reads booking.txt. Also reads files written by v1, which repeated the header line.
std::vector<Booking> parseBookings(std::istream& in);

// Writes one booking line. The header is written only when the file is new.
void writeBooking(std::ostream& out, const Booking& b, bool writeHeader);

// Exact name match (case-insensitive). "Min" no longer matches "Mint".
std::vector<Booking> findBookings(const std::vector<Booking>& all, const std::string& name);

// ---------- ordering ----------
constexpr int kMaxQuantity = 50;
constexpr int kPointsForDiscount = 20;
constexpr double kDiscountRate = 0.20;

double subtotal(const std::vector<OrderLine>& lines);
int itemsIn(const std::vector<OrderLine>& lines);

// 20% off when the customer has at least 20 points, counting this order's items.
double totalAfterDiscount(const std::vector<OrderLine>& lines, int pointsBefore);

}  // namespace cafe
