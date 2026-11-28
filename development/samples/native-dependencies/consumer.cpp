#define DOCTEST_CONFIG_IMPLEMENT
#include "doctest/doctest.h"
#include "nlohmann/json.hpp"
extern "C" {
#include "cJSON.h"
}
#include "uthash.h"
#define QOI_IMPLEMENTATION
#define QOI_NO_STDIO
#include "qoi.h"
#include <cstdlib>
#include <cstring>
#include <memory>

static bool intentional_failure = false;

TEST_CASE("JSON C and C++ APIs interoperate") {
    auto document = nlohmann::json::parse("{\"name\":\"offline\",\"count\":3}");
    CHECK(document.at("count").get<int>() == 3);
    auto encoded = document.dump();
    cJSON* tree = cJSON_Parse(encoded.c_str());
    REQUIRE(tree != nullptr);
    CHECK(cJSON_GetObjectItemCaseSensitive(tree, "count")->valueint == 3);
    CHECK(std::strcmp(cJSON_GetObjectItemCaseSensitive(tree, "name")->valuestring, "offline") == 0);
    cJSON_Delete(tree);
    CHECK(cJSON_Parse("{invalid") == nullptr);
    CHECK_THROWS_AS(static_cast<void>(nlohmann::json::parse("[invalid")), nlohmann::json::parse_error);
}

TEST_CASE("Hash table inserts finds and removes") {
    struct Entry { int id; UT_hash_handle hh; } first{}, second{};
    first.id = 7; second.id = 11;
    Entry* table = nullptr;
    HASH_ADD_INT(table, id, &first);
    HASH_ADD_INT(table, id, &second);
    CHECK(HASH_COUNT(table) == 2);
    int key = 7; Entry* found = nullptr;
    HASH_FIND_INT(table, &key, found);
    CHECK(found == &first);
    HASH_DEL(table, &first);
    HASH_FIND_INT(table, &key, found);
    CHECK(found == nullptr);
    HASH_DEL(table, &second);
    CHECK(table == nullptr);
}

TEST_CASE("QOI lossless RGBA round trip and malformed rejection") {
    const unsigned char pixels[16] = {255,0,0,255, 0,255,0,255, 0,0,255,255, 12,24,36,128};
    qoi_desc description{2, 2, 4, QOI_SRGB};
    int size = 0;
    using QoiMemory = std::unique_ptr<void, decltype(&std::free)>;
    QoiMemory encoded(qoi_encode(pixels, &description, &size), &std::free);
    REQUIRE(encoded != nullptr);
    qoi_desc decoded_description{};
    QoiMemory decoded(qoi_decode(encoded.get(), size, &decoded_description, 4), &std::free);
    REQUIRE(decoded != nullptr);
    CHECK(decoded_description.width == 2);
    CHECK(decoded_description.height == 2);
    CHECK(std::memcmp(decoded.get(), pixels, sizeof pixels) == 0);
    QoiMemory malformed(qoi_decode("bad", 3, &decoded_description, 4), &std::free);
    CHECK(malformed == nullptr);
}

TEST_CASE("Intentional failure proves the runner detects failed assertions") {
    CHECK_FALSE(intentional_failure);
}

int main(int argc, char** argv) {
    if (argc > 2 || (argc == 2 && std::strcmp(argv[1], "--intentional-failure") != 0)) return 2;
    intentional_failure = argc == 2;
    doctest::Context context;
    context.setOption("no-colors", true);
    return context.run();
}
