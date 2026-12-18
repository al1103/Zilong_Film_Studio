-- CutscenePlayer (LocalScript) — plays the 6 s cutscene from ShotData on the player's screen.
-- Part of opuscraft's Roblox Studio kit (docs/roblox-video.md). It mirrors the timing of
-- tools/roblox/obby_short.py: every pose, camera and colour is a pure function of time, so the
-- Studio take matches the Blender preview shot for shot.
--
-- ObbySet copies this script into each player's PlayerGui. It waits START_DELAY seconds,
-- plays once (or loops when D.loop is true), then hands the camera back.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local D = require(ReplicatedStorage:WaitForChild("ShotData"))
local S = D.set
local set = workspace:WaitForChild("ObbySet")
local runner = workspace:WaitForChild("Runner")
local camera = workspace.CurrentCamera
local player = Players.LocalPlayer

local function v(x, y, z)
	return Vector3.new(x, z, y) -- spec is Z-up (Blender), Roblox is Y-up
end
local function lerp(a, b, t)
	return a + (b - a) * t
end
local function smooth(x)
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

-- joints of the R6 rig
local root = runner:WaitForChild("HumanoidRootPart")
local torso = runner:WaitForChild("Torso")
local J = {
	rs = torso:WaitForChild("Right Shoulder"),
	ls = torso:WaitForChild("Left Shoulder"),
	rh = torso:WaitForChild("Right Hip"),
	lh = torso:WaitForChild("Left Hip"),
	neck = torso:WaitForChild("Neck"),
}
local head = runner:WaitForChild("Head")
local faceDecal = head:FindFirstChildOfClass("Decal")
local FWD = D.forward or 1 -- flip to -1 if arms and legs swing the wrong way on your rig

-- ---------------------------------------------------------------- the action (as obby_short.py)
local J0, J1, X0, X1, PEAK = S.jump[1], S.jump[2], S.jump[3], S.jump[4], S.jump[5]

local function sinkZ(a)
	if a < 3.95 then
		return 0
	end
	local t = a - 3.95
	return -0.9 * t * t - 0.05 * math.sin(t * 40)
end

local function runnerState(a)
	if a < J0 then
		local x = lerp(-14, X0 - 0.3, a / J0)
		local ph = a * 2 * math.pi * 3.2
		local sw = 55 * math.sin(ph)
		return { x = x, z = math.abs(math.sin(ph)) * 0.25, lean = 12, arms = { -sw, sw }, legs = { sw, -sw } }, "determined"
	elseif a < J1 then
		local u = (a - J0) / (J1 - J0)
		local tuck = math.sin(u * math.pi)
		local up = 1 - smooth((u - 0.05) / 0.4)
		return {
			x = lerp(X0 - 0.3, X1, u),
			z = 4 * PEAK * u * (1 - u),
			lean = 10 + 8 * tuck,
			arms = { 82 + 80 * up, 75 + 85 * up },
			legs = { 40 * tuck, -30 * tuck },
		}, "determined"
	elseif a < 3.3 then
		local u = (a - J1) / 0.8
		local wob = math.sin(u * math.pi * 3) * (1 - 0.4 * u)
		local spin = (a - J1) * 900
		return { x = X1 + 0.1 * u, z = 0, lean = -22 * wob - 6, arms = { spin, spin + 180 }, legs = { 10 * wob, -8 } }, "scared"
	elseif a < 3.9 then
		local u = smooth((a - 3.3) / 0.6)
		local sw = 35 * math.sin((a - 3.3) * 2 * math.pi * 1.8) * (1 - u * 0.6)
		return { x = lerp(X1 + 0.1, S.pad - 0.6, u), z = 0, lean = lerp(-6, 4, u), arms = { -sw, sw }, legs = { sw, -sw } },
			if a > 3.6 then "happy" else "scared"
	end
	local u = smooth((a - 3.9) / 0.7)
	return { x = S.pad - 0.6, z = sinkZ(a), lean = lerp(4, -4, u), arms = { lerp(0, 10, u), lerp(0, 10, u) }, legs = { 0, 0 }, pitch = lerp(0, -28, u) },
		if a > 4.1 then "scared" else "happy"
end

local function pose(st, face)
	local feet = v(st.x, 0, st.z)
	root.CFrame = CFrame.new(feet) * CFrame.Angles(0, 0, -math.rad(st.lean)) * CFrame.new(0, 3, 0) * CFrame.Angles(0, -math.pi / 2, 0)
	J.ls.Transform = CFrame.Angles(0, 0, -FWD * math.rad(st.arms[1]))
	J.rs.Transform = CFrame.Angles(0, 0, FWD * math.rad(st.arms[2]))
	J.lh.Transform = CFrame.Angles(0, 0, -FWD * math.rad(st.legs[1]))
	J.rh.Transform = CFrame.Angles(0, 0, FWD * math.rad(st.legs[2]))
	J.neck.Transform = CFrame.Angles(math.rad(st.pitch or 0), 0, 0)
	if faceDecal and D.faces and D.faces[face] and D.faces[face] ~= "" then
		faceDecal.Texture = D.faces[face]
	end
end

-- ---------------------------------------------------------------- set pieces
local PINK, CYAN, RED = Color3.fromRGB(255, 46, 158), Color3.fromRGB(26, 217, 255), Color3.fromRGB(255, 13, 5)
local tiles, crumbs, sparks = {}, {}, {}
for i = 1, #S.tiles do
	tiles[i] = set:WaitForChild("Tile" .. i)
end
for k = 1, 5 do
	crumbs[k] = set:WaitForChild("Crumb" .. k)
end
for k = 1, 14 do
	sparks[k] = set:WaitForChild("Spark" .. k)
end
local platform = set:WaitForChild("Checkpoint")
local pad = set:WaitForChild("Pad")
local padOffset = pad:GetAttribute("Offset") or Vector3.new(0.4, 0.9, 0)

local function tileState(i, a)
	local leave = lerp(0, J0, (S.tiles[i] + 1.5 + 14) / 14) + 0.12
	local warn = math.clamp((a - (leave - 0.3)) / 0.3, 0, 1)
	local t = a - leave
	if t <= 0 then
		return 0, 0, warn
	end
	return -22 * t * t, 70 * t * t * (if i % 2 == 0 then 1 else -1), 1
end

local function setPieces(a)
	for i, p in ipairs(tiles) do
		local dz, rot, warn = tileState(i, a)
		p.CFrame = CFrame.new(v(S.tiles[i], 0, -0.5 + dz)) * CFrame.Angles(0, 0, math.rad(rot))
		local base = if i % 2 == 1 then PINK else CYAN
		local flick = if warn < 1 then warn * (0.6 + 0.4 * math.sin(a * 60)) else 1
		p.Color = base:Lerp(RED, flick)
	end
	local sink = sinkZ(a)
	platform.Position = v(S.edge + 4, 0, -0.8 + sink)
	pad.Position = platform.Position + padOffset
	local green = smooth((a - 3.6) / 0.1)
	pad.Color = Color3.fromRGB(115, 115, 122):Lerp(Color3.fromRGB(38, 242, 77), green)
	pad.Material = if green > 0.5 then Enum.Material.Neon else Enum.Material.SmoothPlastic
	for k, c in ipairs(crumbs) do
		local t = a - (2.52 + (k - 1) * 0.05)
		local y = -1.6 + (k - 1) * 0.8
		if t > 0 then
			c.CFrame = CFrame.new(v(S.edge + 0.25 + 0.4 * t, y, -0.3 - 18 * t * t)) * CFrame.Angles(t * 6, t * 9, 0)
		else
			c.CFrame = CFrame.new(v(S.edge + 0.25, y, -0.3))
		end
	end
	for k, c in ipairs(sparks) do
		local t = a - 3.6
		local ang = (k - 1) * 2.399
		if t > 0 then
			local sp = 6 + ((k - 1) % 4)
			c.CFrame = CFrame.new(v(S.pad + math.cos(ang) * sp * t, math.sin(ang) * sp * t, 0.3 + sink + 9 * t - 12 * t * t))
				* CFrame.Angles(t * 7, t * 5, t * 3)
			c.Size = Vector3.one * math.max(0.02, 0.35 * (1 - t * 0.9))
			c.Transparency = 0
		else
			c.Transparency = 1
		end
	end
end

-- ---------------------------------------------------------------- cameras (as camera_for)
local function cameraFor(shot, u, rx, rz)
	local kind = shot.camera
	if kind == "hook" then
		return v(rx + 6.5, lerp(-7.5, -6.8, u), rz + 0.4), v(rx + 0.9, 0, rz + 2.3), 26
	elseif kind == "track" then
		return v(rx + 8.5, -14, 6), v(rx + 1.5, 0, 1.4), 26
	elseif kind == "low" then
		return v(lerp(rx - 6.5, rx - 5, u), lerp(-9.5, -8, u), rz - 3), v(rx + 3, 0, rz + 1), 24
	elseif kind == "edge" then
		return v(lerp(rx + 7.5, rx + 6.8, u), -7, 3.2), v(rx - 0.6, 0, 2.3), 28
	end
	local c = smooth(u)
	return v(lerp(rx - 6, rx - 9, c), lerp(-4, -3, c), lerp(6, 16, c)), v(lerp(rx + 4, rx + 24, c), 0, lerp(2.5, -1, c)), lerp(26, 22, c)
end

-- Blender lens (mm on a 36 mm tall sensor) to Roblox vertical field of view
local function fov(lens)
	return math.deg(2 * math.atan(18 / lens))
end

-- ---------------------------------------------------------------- captions
local gui = Instance.new("ScreenGui")
gui.Name = "CutsceneCaptions"
gui.IgnoreGuiInset = true
gui.ResetOnSpawn = false
gui.Enabled = D.captions ~= false
gui.Parent = player:WaitForChild("PlayerGui")
local label = Instance.new("TextLabel")
label.BackgroundTransparency = 1
label.AnchorPoint = Vector2.new(0.5, 0.5)
label.Size = UDim2.fromScale(0.8, 0.12)
label.Font = Enum.Font.GothamBlack
label.TextScaled = true
label.TextColor3 = Color3.new(1, 1, 1)
label.Text = ""
local stroke = Instance.new("UIStroke")
stroke.Thickness = 5
stroke.Color = Color3.fromRGB(15, 10, 20)
stroke.Parent = label
label.Parent = gui

local function caption(t)
	for i, s in ipairs(D.shots) do
		local first, last = i == 1, i == #D.shots
		local start = if last then s.start + 0.5 else s.start
		if t >= start and t < s.finish then
			local age = t - start
			local pop = 1 + 0.12 * math.max(0, 1 - age / 0.12)
			label.Text = if first then D.hook else s.caption
			label.Position = UDim2.fromScale(0.5, if first then 0.24 elseif last then 0.3 else 0.64)
			label.Size = UDim2.fromScale(0.8 * pop, (if first or last then 0.12 else 0.08) * pop)
			label.TextColor3 = if last then Color3.fromRGB(255, 214, 40) else Color3.new(1, 1, 1)
			return
		end
	end
	label.Text = ""
end

-- ---------------------------------------------------------------- play
local function frame(t)
	local shot = D.shots[#D.shots]
	for _, s in ipairs(D.shots) do
		if t >= s.start and t < s.finish then
			shot = s
			break
		end
	end
	local u = math.clamp((t - shot.start) / (shot.finish - shot.start), 0, 1)
	local a = lerp(shot.action[1], shot.action[2], u)
	local st, face = runnerState(a)
	pose(st, face)
	setPieces(a)
	local pos, aim, lens = cameraFor(shot, u, st.x, st.z)
	camera.CFrame = CFrame.lookAt(pos, aim)
	camera.FieldOfView = fov(lens)
	caption(t)
end

-- hide the player's own avatar from the shots
local function hideAvatar(hidden)
	local char = player.Character
	if not char then
		return
	end
	for _, d in ipairs(char:GetDescendants()) do
		if d:IsA("BasePart") or d:IsA("Decal") then
			d.LocalTransparencyModifier = if hidden then 1 else 0
		end
	end
end

task.wait(D.startDelay or 2)
camera.CameraType = Enum.CameraType.Scriptable
hideAvatar(true)
local total = D.shots[#D.shots].finish
repeat
	local t0 = os.clock()
	frame(0)
	RunService:BindToRenderStep("ObbyCutscene", Enum.RenderPriority.Camera.Value + 1, function()
		frame(math.min(os.clock() - t0, total - 1e-3))
	end)
	task.wait(total)
	RunService:UnbindFromRenderStep("ObbyCutscene")
until not D.loop
label.Text = ""
hideAvatar(false)
camera.CameraType = Enum.CameraType.Custom
