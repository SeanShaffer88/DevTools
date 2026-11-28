-- Original MIT fixture. Standard Lua 5.1 only; no WoW API calls.
local root = assert(arg[1], "Extracted kit root required")
local intentional = arg[2] == "--intentional-failure"
local lu = dofile(root .. "/development/vendor/luaunit/luaunit.lua")
local serializer = dofile(root .. "/development/vendor/libserialize/LibSerialize.lua")
local deflate = dofile(root .. "/development/vendor/libdeflate/LibDeflate.lua")

TestOfflineLibraries = {}
function TestOfflineLibraries:testSerializeRoundTrip()
    local original = { name = "offline", values = { 1, 2, 3 }, enabled = true }
    local encoded = serializer:Serialize(original)
    local success, decoded = serializer:Deserialize(encoded)
    lu.assertTrue(success)
    lu.assertEquals(decoded, original)
end
function TestOfflineLibraries:testCompressedSerializedRoundTrip()
    local original = { payload = string.rep("portable data ", 64), version = 1 }
    local encoded = serializer:Serialize(original)
    local compressed = deflate:CompressDeflate(encoded)
    lu.assertTrue(#compressed < #encoded)
    local expanded = deflate:DecompressDeflate(compressed)
    lu.assertEquals(expanded, encoded)
    local success, decoded = serializer:Deserialize(expanded)
    lu.assertTrue(success)
    lu.assertEquals(decoded, original)
end
function TestOfflineLibraries:testMalformedInputRejected()
    local success = serializer:Deserialize("")
    lu.assertFalse(success)
    local expanded = deflate:DecompressDeflate("not a valid deflate stream")
    lu.assertNil(expanded)
end
function TestOfflineLibraries:testFailureDetection()
    lu.assertFalse(intentional, "intentional failure detector")
end
local failures = lu.LuaUnit.run("TestOfflineLibraries")
print("LUA_KIT_RESULT tests=4 failures=" .. failures)
os.exit(failures == 0 and 0 or 1)
