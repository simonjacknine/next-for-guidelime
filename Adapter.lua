local _, NS = ...

local supported = {[16001]=true, [11509]=true, [20506]=true, [50504]=true}

local function probe()
    if not NS.Readable(GetBuildInfo) or type(GetBuildInfo) ~= "function" then return false end
    local interface = select(4, GetBuildInfo())
    if not NS.Readable(interface) or not supported[interface] then return false end
    if not NS.Readable(C_AddOns) then return false end
    local check = C_AddOns and C_AddOns.IsAddOnLoaded
    if not NS.Readable(check) then return false end
    check = check or IsAddOnLoaded
    if not NS.Readable(check) or type(check) ~= "function" then return false end
    local loading, loaded = check("Guidelime")
    return NS.Readable(loading) and NS.Readable(loaded)
        and (loaded == true or (loaded == nil and loading == true))
end

function NS.Available()
    local ok, available = pcall(probe)
    return ok and available == true
end

function NS.Read(context)
    if not NS.Available() then return nil end
    local guide = _G.GuidelimeDataChar
    if not NS.Readable(guide) then return nil end
    if guide == nil then return {} end
    if type(guide) ~= "table" then return nil end
    local current, buttons = guide.currentGuide, guide.showTargetButtons
    if not NS.Readable(current) or not NS.Readable(buttons) then return nil end
    if current == nil or current == "" or not buttons then return {} end
    if type(current) ~= "string" or (buttons ~= "LEFT" and buttons ~= "RIGHT" and buttons ~= true) then
        return nil
    end

    -- Guidelime hides unused slots but retains their old NPCs. IsShown also
    -- works with a closed guide window. Probe one extra slot to detect overflow.
    local rows, seen, hadButtons = {}, {}, false
    for index = 1, 65 do
        local button = _G["GuidelimeTargetButton" .. index]
        if not NS.Readable(button) then return nil end
        if button == nil then break end
        if type(button) ~= "table" then return nil end
        local isShown = button.IsShown
        if not NS.Readable(isShown) or type(isShown) ~= "function" then return nil end
        local shown = isShown(button)
        if not NS.Readable(shown) or type(shown) ~= "boolean" then return nil end
        if not shown then break end
        if index > 64 then return nil end
        hadButtons = true

        local name = NS.SafeName(button.npc)
        if name and not seen[name] then
            seen[name] = true
            local id = button.npcId
            rows[#rows + 1] = {targetName=name, scope="guide", entityKind="npc", intent="interact",
                npcID=NS.Integer(id) and id or nil, priorityHint=#rows == 0 and "primary" or nil}
        end
    end
    if hadButtons and #rows == 0 then return nil end
    return rows
end
