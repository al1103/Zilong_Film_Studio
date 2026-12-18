--!strict
-- ObbySet (Script) — builds the lava obby set from ShotData, makes the blocky R6 runner and
-- hands each player the cutscene player. Part of opuscraft's Roblox Studio kit
-- (docs/roblox-video.md). Original set and character, built from plain Parts; no outside assets.
--
-- Put the whole kit folder in Workspace (or ServerScriptService) and press Play.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Lighting = game:GetService("Lighting")

local kit = script.Parent
local shotData = kit:WaitForChild("ShotData")
shotData.Parent = ReplicatedStorage
local D = require(shotData) :: any
local S = D.set

-- Blender is Z-up, Roblox is Y-up: (x, y, z) in the spec is (x, z, y) here.
local function v(x: number, y: number, z: number): Vector3
	return Vector3.new(x, z, y)
end

-- park the template's baseplate and spawn (kept in ServerStorage, never deleted): the lava sits below y = 0
local ServerStorage = game:GetService("ServerStorage")
for _, name in ipairs({ "Baseplate", "SpawnLocation" }) do
	local old = workspace:FindFirstChild(name)
	if old then
		old.Parent = ServerStorage
	end
end

local folder = Instance.new("Folder")
folder.Name = "ObbySet"
folder.Parent = workspace

local function part(name: string, size: Vector3, pos: Vector3, color: Color3, material: Enum.Material?): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.Size = size
	p.Position = pos
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = folder
	return p
end

local PINK = Color3.fromRGB(255, 46, 158)
local CYAN = Color3.fromRGB(26, 217, 255)

-- lava sea
part("Lava", Vector3.new(600, 1, 600), v(60, 0, -9.5), Color3.fromRGB(255, 90, 10), Enum.Material.Neon)

for i, x in ipairs(S.tiles) do
	part("Tile" .. i, Vector3.new(3, 1, 4), v(x, 0, -0.5), if i % 2 == 1 then PINK else CYAN, Enum.Material.Neon)
end

local platform = part("Checkpoint", Vector3.new(8, 1.6, 8), v(S.edge + 4, 0, -0.8), Color3.fromRGB(140, 143, 153))
local pad = part("Pad", Vector3.new(3, 0.3, 3), v(S.pad, 0, 0.1), Color3.fromRGB(115, 115, 122))
pad:SetAttribute("Offset", pad.Position - platform.Position)
for k = 1, 5 do
	part("Crumb" .. k, Vector3.new(0.5, 0.5, 0.6), v(S.edge + 0.25, -1.6 + (k - 1) * 0.8, -0.3), platform.Color)
end
for k = 1, 14 do
	local c = part("Spark" .. k, Vector3.new(0.35, 0.35, 0.35), v(S.pad, 0, 0.3), Color3.fromRGB(50, 255, 115), Enum.Material.Neon)
	c.Transparency = 1
end
for k, st in ipairs(S.stages) do
	local x, w, z = st[1], st[2], st[3]
	part("Stage" .. (k + 1), Vector3.new(w + 2, 1.2, 4.5), v(x, ((k - 1) % 3 - 1) * 2.5, z - 0.6),
		if k % 2 == 1 then PINK else CYAN, Enum.Material.Neon)
end

-- players spawn far behind every camera
local spawn = Instance.new("SpawnLocation")
spawn.Anchored = true
spawn.Size = Vector3.new(12, 1, 12)
spawn.Position = v(-40, -60, 10)
spawn.Transparency = 1
spawn.Parent = folder

-- the runner: a stock R6 rig from a HumanoidDescription (original colours, no catalog items)
local desc = Instance.new("HumanoidDescription")
local skin = Color3.fromRGB(242, 184, 128)
desc.HeadColor, desc.LeftArmColor, desc.RightArmColor = skin, skin, skin
desc.TorsoColor = Color3.fromRGB(255, 107, 13)
desc.LeftLegColor, desc.RightLegColor = Color3.fromRGB(31, 33, 51), Color3.fromRGB(31, 33, 51)
local runner = Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R6)
runner.Name = "Runner"
local hum = runner:FindFirstChildOfClass("Humanoid") :: Humanoid
hum.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
local animate = runner:FindFirstChild("Animate")
if animate then
	animate:Destroy() -- the cutscene poses the joints itself
end
for _, d in ipairs(runner:GetDescendants()) do
	if d:IsA("BasePart") then
		d.CanCollide = false
		d.Anchored = d.Name == "HumanoidRootPart"
	end
end
local cap = Instance.new("Part")
cap.Name = "Cap"
cap.Size = Vector3.new(1.35, 0.42, 1.3)
cap.Color = Color3.fromRGB(26, 184, 89)
cap.CanCollide = false
cap.Massless = true
local head = runner:FindFirstChild("Head") :: BasePart
cap.CFrame = head.CFrame * CFrame.new(0, 0.55, 0)
local weld = Instance.new("WeldConstraint")
weld.Part0, weld.Part1 = head, cap
weld.Parent = cap
cap.Parent = runner
runner.Parent = workspace

-- dusk light, like the Blender preview
Lighting.ClockTime = 18.1
Lighting.Brightness = 2
Lighting.OutdoorAmbient = Color3.fromRGB(160, 110, 130)
local atmos = Lighting:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere")
atmos.Density = 0.32
atmos.Color = Color3.fromRGB(230, 140, 150)
atmos.Decay = Color3.fromRGB(120, 60, 110)
atmos.Haze = 1.6
atmos.Parent = Lighting
local bloom = Lighting:FindFirstChildOfClass("BloomEffect") or Instance.new("BloomEffect")
bloom.Intensity, bloom.Size, bloom.Threshold = 0.9, 32, 1.4
bloom.Parent = Lighting

-- give every player the cutscene (LocalScripts run under PlayerGui)
local client = kit:WaitForChild("CutscenePlayer")
local function give(player: Player)
	local gui = player:WaitForChild("PlayerGui")
	client:Clone().Parent = gui
end
Players.PlayerAdded:Connect(give)
for _, p in ipairs(Players:GetPlayers()) do
	task.spawn(give, p)
end
