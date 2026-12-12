#include "cafe.hpp"

#include <algorithm>
#include <cctype>
#include <cstdio>
#include <istream>
#include <ostream>
#include <sstream>

namespace cafe {

namespace {
const std::string kBookingHeader = "Name\tPeople\tTime";

bool isHeaderLine(const std::string& line) {
    std::string lower = toLower(trim(line));
    return lower.rfind("name\t", 0) == 0 || lower.rfind("name ", 0) == 0;
}

std::vector<std::string> splitTabs(const std::string& line) {
    std::vector<std::string> parts;
    std::string part;
    std::istringstream in(line);
    while (std::getline(in, part, '\t')) {
        part = trim(part);
        if (!part.empty()) parts.push_back(part);  // v1 used "\t\t", so skip empties
    }
    return parts;
}
}  // namespace

std::string trim(const std::string& s) {
    size_t start = 0, end = s.size();
    while (start < end && std::isspace(static_cast<unsigned char>(s[start]))) ++start;
    while (end > start && std::isspace(static_cast<unsigned char>(s[end - 1]))) --end;
    return s.substr(start, end - start);
}

std::string toLower(std::string s) {
    for (char& c : s) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    return s;
}

std::optional<int> parseInt(const std::string& text) {
    std::string t = trim(text);
    if (t.empty() || t.size() > 9) return std::nullopt;
    size_t i = (t[0] == '-' || t[0] == '+') ? 1 : 0;
    if (i == t.size()) return std::nullopt;
    for (size_t j = i; j < t.size(); ++j)
        if (!std::isdigit(static_cast<unsigned char>(t[j]))) return std::nullopt;
    return std::stoi(t);
}

std::optional<std::string> normalizeTime(const std::string& text) {
    std::string t = trim(text);
    size_t sep = t.find_first_of(".:");
    if (sep == std::string::npos) return std::nullopt;
    auto h = parseInt(t.substr(0, sep));
    std::string minPart = t.substr(sep + 1);
    auto m = parseInt(minPart);
    if (!h || !m || minPart.size() != 2) return std::nullopt;
    if (*h < 0 || *h > 23 || *m < 0 || *m > 59) return std::nullopt;
    char buf[6];
    std::snprintf(buf, sizeof buf, "%02d:%02d", *h, *m);
    return std::string(buf);
}

std::vector<MenuItem> parseMenu(std::istream& in) {
    std::vector<MenuItem> menu;
    std::string line, category = "Other";
    while (std::getline(in, line)) {
        std::string t = trim(line);
        if (t.empty()) continue;
        if (t.front() == '[' && t.back() == ']') {
            category = t.substr(1, t.size() - 2);
            continue;
        }
        size_t tab = t.rfind('\t');
        if (tab == std::string::npos) continue;
        std::string name = trim(t.substr(0, tab));
        std::string priceText = trim(t.substr(tab + 1));
        try {
            size_t used = 0;
            double price = std::stod(priceText, &used);
            if (used != priceText.size() || price < 0 || name.empty()) continue;
            menu.push_back({category, name, price});
        } catch (const std::exception&) {
            // a line that is not "name<TAB>price" is skipped, not fatal
        }
    }
    return menu;
}

std::optional<MenuItem> findItem(const std::vector<MenuItem>& menu, const std::string& name) {
    // compare without spaces and case, so "Mango Smoothie", "mango  smoothie" and
    // "MangoSmoothie" all match the same item
    auto key = [](const std::string& s) {
        std::string out;
        for (char c : toLower(s))
            if (!std::isspace(static_cast<unsigned char>(c))) out += c;
        return out;
    };
    std::string wanted = key(name);
    if (wanted.empty()) return std::nullopt;
    for (const auto& item : menu)
        if (key(item.name) == wanted) return item;
    return std::nullopt;
}

std::string validateBooking(const Booking& b) {
    if (trim(b.name).empty()) return "Please enter a name.";
    if (b.name.find('\t') != std::string::npos) return "Names cannot contain tabs.";
    if (b.people < 1 || b.people > kMaxPeople)
        return "Number of customers must be between 1 and " + std::to_string(kMaxPeople) + ".";
    if (!normalizeTime(b.time)) return "Please enter a time like 15:00 or 15.00.";
    return "";
}

std::vector<Booking> parseBookings(std::istream& in) {
    std::vector<Booking> all;
    std::string line;
    while (std::getline(in, line)) {
        if (trim(line).empty() || isHeaderLine(line)) continue;
        auto parts = splitTabs(line);
        if (parts.size() < 3) continue;
        auto people = parseInt(parts[parts.size() - 2]);
        auto time = normalizeTime(parts.back());
        if (!people || !time) continue;
        std::string name = parts[0];
        for (size_t i = 1; i + 2 < parts.size(); ++i) name += " " + parts[i];
        all.push_back({name, *people, *time});
    }
    return all;
}

void writeBooking(std::ostream& out, const Booking& b, bool writeHeader) {
    if (writeHeader) out << kBookingHeader << '\n';
    out << trim(b.name) << '\t' << b.people << '\t' << normalizeTime(b.time).value_or(b.time) << '\n';
}

std::vector<Booking> findBookings(const std::vector<Booking>& all, const std::string& name) {
    std::vector<Booking> found;
    std::string wanted = toLower(trim(name));
    for (const auto& b : all)
        if (toLower(trim(b.name)) == wanted) found.push_back(b);
    return found;
}

double subtotal(const std::vector<OrderLine>& lines) {
    double sum = 0;
    for (const auto& l : lines) sum += l.item.price * l.quantity;
    return sum;
}

int itemsIn(const std::vector<OrderLine>& lines) {
    int n = 0;
    for (const auto& l : lines) n += l.quantity;
    return n;
}

double totalAfterDiscount(const std::vector<OrderLine>& lines, int pointsBefore) {
    double sum = subtotal(lines);
    if (pointsBefore + itemsIn(lines) >= kPointsForDiscount) sum *= (1.0 - kDiscountRate);
    return sum;
}

}  // namespace cafe
