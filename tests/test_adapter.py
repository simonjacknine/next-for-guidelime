"""Exercise Guidelime's numbered buttons with the real Guide helpers in Lua 5.1."""
from pathlib import Path

import pytest
from lupa.lua51 import LuaRuntime


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def lua():
    runtime = LuaRuntime(unpack_returned_tuples=True)
    runtime.execute("""
        NS = {}
        setmetatable(_G, {__index=function(_, key) error("early lookup: " .. key) end})
    """)
    for path in ("Guide.lua", "Adapter.lua"):
        runtime.execute((ROOT / path).read_text(encoding="utf-8"), "NextGuidelime", runtime.globals().NS)
    runtime.execute("""
        setmetatable(_G, nil)
        secret = {}
        function issecretvalue(v) return rawequal(v, secret) end
        interface, loaded = 16001, true
        function GetBuildInfo() return "1.60.1", "", "", interface end
        C_AddOns = {IsAddOnLoaded=function(name)
            local active = name == "Guidelime" and loaded
            return active, active
        end}
        GuidelimeDataChar = {currentGuide="Test guide", showTargetButtons="LEFT"}
        probes = 0
        function button(index, npc, id)
            local b = {npc=npc, npcId=id, shown=true, spell="Unrelated Spell", useItemId=456,
                IsShown=function(self) probes = probes + 1; return self.shown end,
                IsVisible=function() return false end, GetAttribute=error, Click=error}
            _G["GuidelimeTargetButton" .. index] = b
            return b
        end
        button("Multi", "Ignore this")
        first = button(1, "Quest Giver", 123)
        function invalid()
            local ok, rows = pcall(NS.Read, {})
            return not ok or rows == nil
        end
    """)
    return runtime


def test_probe_is_lazy_and_handles_late_loading_and_the_legacy_loader(lua):
    lua.execute("""
        loaded = false
        assert(NS.Available() == false)
        loaded = true
        assert(NS.Available() == true)
        C_AddOns = nil
        function IsAddOnLoaded(name) return name == "Guidelime" end
        assert(NS.Available() == true and probes == 0)
        assert(NS.Read({})[1].targetName == "Quest Giver")
    """)


@pytest.mark.parametrize("change", [
    "interface = 11509", "interface = 15999", "interface = 17000", "interface = 120105",
    "interface = '16001'", "secret = interface", "GetBuildInfo = nil", "GetBuildInfo = error",
    "loaded = false", "loaded = 1", "secret = true", "C_AddOns = nil",
    "C_AddOns.IsAddOnLoaded = error", "secret = C_AddOns.IsAddOnLoaded",
    "secret = GetBuildInfo", "secret = C_AddOns",
    "C_AddOns.IsAddOnLoaded = function() return true, false end",
    "C_AddOns.IsAddOnLoaded = function() return true, secret end",
])
def test_unavailable_host_does_not_read_buttons(lua, change):
    lua.execute(change)
    lua.execute("assert(NS.Available() == false and invalid() and probes == 0)")


def test_keeps_first_clean_name_and_id_in_button_order_even_with_hidden_parent(lua):
    lua.execute("""
        GuidelimeDataChar.showTargetButtons = "RIGHT"
        first.npc = "Bad;name"
        button(2, " |cffffaa00Änne|r ", 124)
        button(3, "Änne", 125)
        button(4, "Waldwolf", 126)
    """)
    rows = lua.eval("NS.Read({})")
    assert set(rows) == {1, 2}
    assert dict(rows[1]) == dict(targetName="Änne", npcID=124, scope="guide",
                                 entityKind="npc", intent="interact", priorityHint="primary")
    assert dict(rows[2]) == dict(targetName="Waldwolf", npcID=126, scope="guide",
                                 entityKind="npc", intent="interact")


def test_recycling_and_guide_changes_cannot_mutate_or_reuse_past_rows(lua):
    lua.execute("""
        local before, again = NS.Read({}), NS.Read({})
        assert(before ~= again and before[1] ~= again[1])
        first.npc, first.npcId = "Quest Receiver", 456
        local after = NS.Read({})
        assert(after[1].targetName == "Quest Receiver" and after[1].npcID == 456)
        assert(before[1].targetName == "Quest Giver" and before[1].npcID == 123)
        first.shown = false
        local empty = NS.Read({})
        assert(next(empty) == nil and empty ~= NS.Read({}))
        button(1, "Next Guide NPC", 789)
        assert(NS.Read({})[1].targetName == "Next Guide NPC")
    """)


@pytest.mark.parametrize("gap", ["nil", "button(2, 'Recycled', 42)"])
def test_first_missing_or_hidden_slot_ends_the_list(lua, gap):
    lua.execute(f"second = {gap}")
    lua.execute("""
        if second then second.shown = false end
        button(3, "Stale", 321).IsShown = error
        local rows = NS.Read({})
        assert(#rows == 1 and rows[1].targetName == "Quest Giver")
    """)


@pytest.mark.parametrize("change", [
    "GuidelimeDataChar = nil", "GuidelimeDataChar.currentGuide = nil",
    "GuidelimeDataChar.currentGuide = ''", "GuidelimeDataChar.showTargetButtons = false",
    "GuidelimeDataChar.showTargetButtons = nil", "GuidelimeTargetButton1 = nil",
])
def test_inactive_or_travel_only_guide_is_empty(lua, change):
    lua.execute(change)
    lua.execute("assert(next(NS.Read({})) == nil and probes == 0)")


@pytest.mark.parametrize("change", [
    "secret = GuidelimeDataChar", "secret = 'Test guide'", "secret = 'LEFT'",
    "GuidelimeDataChar.currentGuide = 1", "GuidelimeDataChar.showTargetButtons = {}",
    "secret = first", "secret = first.IsShown", "first.IsShown = nil",
    "first.IsShown = error", "first.shown = secret", "first.shown = 1",
    "button(2, 'Other').IsShown = error",
])
def test_broken_or_secret_host_state_cannot_publish_partial_results(lua, change):
    lua.execute(change)
    lua.execute("assert(invalid())")


@pytest.mark.parametrize("change", [
    "secret = first.npc", "first.npc = nil", "first.npc = 'Bad;name'",
    "first.npc = 'Bad/run'", "first.npc = '[help] Bad'", "first.npc = string.rep('x', 181)",
])
def test_unsafe_names_are_skipped_and_the_first_usable_name_is_primary(lua, change):
    lua.execute(change)
    lua.execute("""
        assert(invalid())
        button(2, "Valid NPC")
        local rows = NS.Read({})
        assert(#rows == 1 and rows[1].targetName == "Valid NPC" and rows[1].priorityHint == "primary")
        first.shown = false
        assert(next(NS.Read({})) == nil)
    """)


@pytest.mark.parametrize("change", [
    "secret = 123", "first.npcId = nil", "first.npcId = '123'", "first.npcId = 0",
    "first.npcId = 2.5", "first.npcId = 2147483648", "first.npcId = 0/0",
])
def test_bad_optional_id_does_not_discard_the_name_or_borrow_a_duplicate_id(lua, change):
    lua.execute(change)
    lua.execute("""
        button(2, "Quest Giver", 456)
        local rows = NS.Read({})
        assert(#rows == 1 and rows[1].targetName == "Quest Giver" and rows[1].npcID == nil)
    """)


def test_bounds_the_scan_even_when_a_host_keeps_returning_buttons(lua):
    lua.execute("""
        for i = 2, 65 do button(i, "NPC " .. i, i) end
        GuidelimeTargetButton65.shown = false
        assert(#NS.Read({}) == 64)
        GuidelimeTargetButton65.shown = true
        probes = 0
        assert(invalid() and probes <= 65)
    """)
