-- Drives the game in PCSX-Redux from a plan (tools/redux.py runs it). Based on the Road Rash drive.lua.
-- YM_PLAN: a Lua file returning a list of steps, each one of:
--   { frame = N, press = "START", hold = 6 }   hold a button for `hold` frames (default 6)
--   { frame = N, shot = "name" }                 save the displayed picture (name.raw + name.txt -> name.png)
--   { frame = N, dump = "name" }                 save main memory (name.ram) and video memory (name.vram)
--   { frame = N, peek = 0x80123456, len = 16 }   print memory bytes (hex) at that address
--   { frame = N, state = "name" }                save a PCSX-Redux save state (name.sstate, gzip, loadable in the GUI)
--   { frame = N, pc = true }                    print pc, ra, sp, v0, a0
--   { frame = N, poke = 0x80123456, value = V, size = 2 }  write memory (little-endian)
--   { frame = N, load = "file", addr = 0x80123456 }   copy a file into memory (test only)
--   { frame = N, bp = ADDR, max = N, a0bytes = N }  log calls (registers; a0bytes: memory at a0, or at register `reg`); needs -debugger
--   { frame = N, patch = ADDR, old = W, value = W }  from then on: as soon as the word at ADDR is `old`, make it `value` (once)
--   { frame = N, quit = true }                   stop
-- YM_LOAD (optional): a save state to load before frame 1. Frames are vertical blanks (60 a second).
local ffi = require("ffi")
local out = os.getenv("YM_OUT") or "out/redux"
local plan = dofile(os.getenv("YM_PLAN"))
local pad = PCSX.SIO0.slots[1].pads[1]
local B = PCSX.CONSTS.PAD.BUTTON
local frame = 0
local releases = {}
local loaded = false
ym_bps = {}

local function save(name, slice)
    local f = Support.File.open(out .. "/" .. name, "TRUNCATE")
    f:writeMoveSlice(slice)
    f:close()
end

ym_drive = PCSX.Events.createEventListener("GPU::Vsync", function()
    if not loaded and os.getenv("YM_LOAD") then
        loaded = true
        local f = Support.File.open(os.getenv("YM_LOAD"), "READ")
        local z = Support.File.zReader(f)
        PCSX.loadSaveState(z)
        print("F0 loaded " .. os.getenv("YM_LOAD"))
        return
    end
    frame = frame + 1
    for i = #releases, 1, -1 do
        if releases[i].at <= frame then
            pad.clearOverride(B[releases[i].button])
            table.remove(releases, i)
        end
    end
    for _, s in ipairs(plan) do
        if s.patch and not s.done and frame >= s.frame then
            local m = ffi.cast("uint32_t*", ffi.cast("uint8_t*", PCSX.getMemPtr()) + bit.band(s.patch, 0x1FFFFF))
            if tonumber(m[0]) == s.old then
                m[0] = s.value; s.done = true
                print(string.format("F%d patch %08x = %08x", frame, s.patch, s.value))
            end
        end
        if s.frame == frame then
            if s.press then
                pad.setOverride(B[s.press])
                releases[#releases + 1] = { button = s.press, at = frame + (s.hold or 6) }
                print(string.format("F%d press %s", frame, s.press))
            end
            if s.shot then
                local shot = PCSX.GPU.takeScreenShot()
                local f = Support.File.open(out .. "/" .. s.shot .. ".txt", "TRUNCATE")
                f:write(string.format("%d %d %d\n", shot.width, shot.height, tonumber(shot.bpp)))
                f:close()
                save(s.shot .. ".raw", shot.data)
                print(string.format("F%d shot %s %dx%d", frame, s.shot, shot.width, shot.height))
            end
            if s.dump then
                local ram = PCSX.getMemPtr()
                local f = Support.File.open(out .. "/" .. s.dump .. ".ram", "TRUNCATE")
                f:write(ram, 2 * 1024 * 1024)
                f:close()
                save(s.dump .. ".vram", PCSX.GPU.getVRAM())
                local r = PCSX.getRegisters()
                print(string.format("F%d dump %s pc=%08x ra=%08x sp=%08x", frame, s.dump, tonumber(r.pc), tonumber(r.GPR.n.ra), tonumber(r.GPR.n.sp)))
            end
            if s.peek then
                local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
                local t = {}
                for i = 0, (s.len or 16) - 1 do
                    t[#t + 1] = string.format("%02x", mem[bit.band(s.peek + i, 0x1FFFFF)])
                end
                print(string.format("F%d peek %08x %s", frame, s.peek, table.concat(t, " ")))
            end
            if s.state then
                local ok, err = pcall(function()
                    -- uncompressed; tools/redux.py gzips it into name.sstate (the GUI's format)
                    save(s.state .. ".sstate.pb", PCSX.createSaveState())
                end)
                print(string.format("F%d state %s %s", frame, s.state, ok and "ok" or tostring(err)))
            end
            if s.pc then
                -- where the CPU is (pc, ra, sp): sample several in a row to find a loop
                local r = PCSX.getRegisters()
                print(string.format("F%d pc=%08x ra=%08x sp=%08x v0=%08x a0=%08x", frame, tonumber(r.pc),
                    tonumber(r.GPR.n.ra), tonumber(r.GPR.n.sp), tonumber(r.GPR.n.v0), tonumber(r.GPR.n.a0)))
            end
            if s.poke then
                local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
                local a = bit.band(s.poke, 0x1FFFFF)
                for i = 0, (s.size or 2) - 1 do mem[a + i] = bit.band(bit.rshift(s.value, 8 * i), 0xFF) end
                print(string.format("F%d poke %08x = %x", frame, s.poke, s.value))
            end
            if s.load then  -- copy a file into main memory at s.addr (test only: new code into an older state)
                local f = Support.File.open(s.load, "READ")
                local data = f:read(f:size())
                f:close()
                local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
                local a = bit.band(s.addr, 0x1FFFFF)
                local str = tostring(data)
                for i = 1, #str do mem[a + i - 1] = string.byte(str, i) end
                print(string.format("F%d load %s at %08x (%d bytes)", frame, s.load, s.addr, #str))
            end
            if s.bp then
                -- breakpoint: print where it was hit (pc, ra, a0-a3, sp) up to s.max times; needs -debugger
                local hits, max, a = 0, s.max or 10, s.bp
                ym_bps[#ym_bps + 1] = PCSX.addBreakpoint(a, s.kind or "Exec", s.width or 4, "ym", function()
                    pcall(function()
                        local r = PCSX.getRegisters()
                        if s.notra and tonumber(r.GPR.n.ra) == s.notra then return end  -- skip one caller
                        if s.ifmem and ffi.cast("uint8_t*", PCSX.getMemPtr())[bit.band(s.ifmem, 0x1FFFFF)] ~= s.ifbyte then return end
                        if s.ifreg and tonumber(r.GPR.n[s.ifreg]) ~= s.ifval then return end  -- only when reg == value
                        if s.uniq then  -- log each value of register s.uniq once (e.g. every glyph code drawn)
                            s.seen = s.seen or {}
                            local v = tonumber(r.GPR.n[s.uniq])
                            if s.seen[v] then return end
                            s.seen[v] = true
                        end
                        if hits < max then
                            hits = hits + 1
                            local g = r.GPR.n
                            print(string.format("HIT %08x F%d pc=%08x ra=%08x a0=%08x a1=%08x a2=%08x a3=%08x sp=%08x s0-7=%08x %08x %08x %08x %08x %08x %08x %08x",
                                a, frame, tonumber(r.pc), tonumber(g.ra), tonumber(g.a0), tonumber(g.a1),
                                tonumber(g.a2), tonumber(g.a3), tonumber(g.sp), tonumber(g.s0), tonumber(g.s1),
                                tonumber(g.s2), tonumber(g.s3), tonumber(g.s4), tonumber(g.s5), tonumber(g.s6), tonumber(g.s7)))
                            if s.memat then  -- also print YM bytes at a fixed address (memat, memlen)
                                local mem = ffi.cast("uint8_t*", PCSX.getMemPtr())
                                local t = {}
                                for i = 0, (s.memlen or 64) - 1 do t[#t + 1] = string.format("%02x", mem[bit.band(s.memat + i, 0x1FFFFF)]) end
                                print("HITMEM " .. table.concat(t, " "))
                            end
                            if s.a0bytes then  -- also print memory at a0 (e.g. the RECT of LoadImage)
                                local a0 = tonumber(g[s.reg or "a0"])
                                local mem, mask = ffi.cast("uint8_t*", PCSX.getMemPtr()), 0x1FFFFF
                                if bit.band(a0, 0x1FFFFC00) == 0x1F800000 then  -- scratchpad
                                    mem, mask = ffi.cast("uint8_t*", PCSX.getScratchPtr()), 0x3FF
                                end
                                local t = {}
                                for i = 0, s.a0bytes - 1 do t[#t + 1] = string.format("%02x", mem[bit.band(a0 + i, mask)]) end
                                print("HITMEM " .. table.concat(t, " "))
                            end
                        end
                    end)
                    return true
                end)
            end
            if s.quit then
                print(string.format("F%d quit", frame))
                PCSX.quit(0)
            end
        end
    end
end)
