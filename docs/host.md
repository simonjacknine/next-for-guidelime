# Guidelime guide targets

Select a guide and enable the left or right target buttons in Guidelime. The Next! alpha registers `guide:guidelime`. Connect controls activation. The adapter checks the supported interfaces and that Guidelime has finished loading.

**Client preview** · WoW Forever, Classic Era, TBC Anniversary, Mists Classic. The [manifest](../tools/product.json) pins the tested interface numbers. Verify the host in game before release.

The [6.027 archive](https://www.curseforge.com/wow/addons/guidelime/files/10119811) loads ActionButtons.lua in its Vanilla, TBC, Mists and Camelot TOCs. Enable the guide’s target buttons.

## Host versions checked

| Reference | Source evidence |
| --- | --- |
| [6.026](https://github.com/max-ri/Guidelime/blob/07d634a34cf5e53ae067e49700ef544fbad5b85e/Guidelime/Guidelime-Camelot.toc) | The [original button implementation](https://github.com/max-ri/Guidelime/blob/07d634a34cf5e53ae067e49700ef544fbad5b85e/Guidelime/ActionButtons.lua#L220-L372) and Forever TOC match the [legacy reader](https://github.com/simonjacknine/next/blob/f8ca33fbacf14aca8d17c324d366c4e4a03fdace/QuestTargets/RestedXP.lua#L165-L194). |
| [6.027](https://www.curseforge.com/wow/addons/guidelime/files/10119811) | The Forever TOC still lists 16001. [ActionButtons.lua](https://github.com/max-ri/Guidelime/blob/v6.027/Guidelime/ActionButtons.lua) is unchanged between the two source references. |

Guidelime keeps the active steps private. Its published button fields are implementation details. Recheck them when the host changes.

## Reading the current step

Each read checks `GuidelimeDataChar.currentGuide` and `showTargetButtons`. An inactive guide, disabled buttons or no shown targets yields a fresh empty list. A coordinate alone supplies no target.

Guidelime hides unused buttons without clearing the old NPC fields. The reader walks `GuidelimeTargetButton1`, `GuidelimeTargetButton2` and so on until the first missing or hidden slot. It uses `IsShown()` so closing the parent window preserves active targets. It ignores the combined `Multi` button, macro attributes, spells and items. It never clicks, modifies or retains a frame.

The first occurrence of each cleaned `npc` name wins, including its optional positive integer `npcId`. The reader emits `targetName` and optional `npcID` in button order, with `scope="guide"`, `entityKind="npc"` and `intent="interact"`. Only the first accepted name gets `priorityHint="primary"`. The button fields do not establish hostility. Core can suppress implicit friendliness for a matching native target.

Unsafe or secret names are skipped. Invalid or secret IDs are omitted. An entirely unusable set of shown names, unreadable guide or visibility state, a failed button call or a shown 65th slot invalidates the read. The adapter keeps no prior result or subscription.

## Verification

Run `python -m pytest -q tests/test_adapter.py` with Lupa's Lua 5.1 runtime. In Forever, compare pickup, turn-in, named kill and travel steps with the guide window open and closed. Change guides, disable buttons and repeat after combat. Check the master button and hotkey for stale targets and blocked actions. Mocked frames cannot verify live visibility, combat timing or taint.
