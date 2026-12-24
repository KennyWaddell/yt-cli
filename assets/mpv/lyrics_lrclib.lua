-- YT-CLI LRCLIB Synchronized Lyrics Script for MPV
-- Fetches .lrc lyrics asynchronously on track change without blocking playback.

local mp = require("mp")
local utils = require("mp.utils")

math.randomseed(os.time())
local USER_AGENT = "YT-CLI/1.8 (https://github.com/KennyWaddell/yt-cli)"
local SESSION_ID = tostring(os.time()) .. "_" .. tostring(math.random(1000, 9999))
local temp_files = {}
local seq_counter = 0
local last_key = ""

local function url_encode(str)
    if not str then return "" end
    str = str:gsub("\n", "\r\n")
    str = str:gsub("([^%w%-_%.~ ])", function(c)
        return string.format("%%%02X", string.byte(c))
    end)
    return str:gsub(" ", "+")
end

local function trim(s)
    return (s:gsub("^%s*(.-)%s*$", "%1"))
end

local function clean_title(raw)
    if not raw or raw == "" then return "" end
    local s = raw
    s = s:gsub("%s+|%s+.*$", "")
    s = s:gsub("%s+//%s+.*$", "")
    local patterns = {
        "%([^)]*[Oo]fficial[^)]*%)",
        "%[[^%]]*[Oo]fficial[^%]]*%]",
        "%([^)]*[Ll]yric[s]?[^)]*%)",
        "%[[^%]]*[Ll]yric[s]?[^%]]*%]",
        "%([^)]*[Ll]etra[^)]*%)",
        "%[[^%]]*[Ll]etra[^%]]*%]",
        "%([^)]*[Vv]ideo[^)]*%)",
        "%[[^%]]*[Vv]ideo[^%]]*%]",
        "%([^)]*[Aa]udio[^)]*%)",
        "%[[^%]]*[Aa]udio[^%]]*%]",
        "%([^)]*[Rr]emaster[^)]*%)",
        "%[[^%]]*[Rr]emaster[^%]]*%]",
        "%([^)]*[Hh][Dd][^)]*%)",
        "%[[^%]]*[Hh][Dd][^%]]*%]",
        "%([^)]*4[Kk][^)]*%)",
        "%[[^%]]*4[Kk][^%]]*%]",
        "%([^)]*[Ss]ub[^)]*%)",
        "%[[^%]]*[Ss]ub[^%]]*%]",
        "%([^)]*[Ff]eat%.?[^)]*%)",
        "%[[^%]]*[Ff]eat%.?[^%]]*%]",
        "%([^)]*[Ff]t%.?[^)]*%)",
        "%[[^%]]*[Ff]t%.?[^%]]*%]",
    }
    for _, pat in ipairs(patterns) do
        s = s:gsub(pat, "")
    end
    s = s:gsub("%s+", " ")
    return trim(s)
end

local function clean_artist(raw)
    if not raw or raw == "" then return "" end
    local s = raw:gsub("%s*%-%s*[Tt]opic$", "")
    return trim(s)
end

local function get_track_artist_and_duration()
    local meta = mp.get_property_native("metadata") or {}
    local artist = ""
    for k, v in pairs(meta) do
        local kl = tostring(k):lower()
        if (kl == "artist" or kl == "uploader" or kl == "album_artist") and type(v) == "string" and v ~= "" then
            artist = clean_artist(v)
            if kl == "artist" then break end
        end
    end
    local dur = mp.get_property_number("duration")
    if dur then dur = math.floor(dur + 0.5) end
    return artist, dur
end

local function get_temp_dir()
    return os.getenv("TEMP") or os.getenv("TMP") or "/tmp"
end

local function apply_lrc(lrc_text)
    if not lrc_text or lrc_text == "" then return false end
    seq_counter = seq_counter + 1
    local sep = package.config:sub(1, 1)
    local path = get_temp_dir() .. sep .. "ytcli_lyrics_" .. SESSION_ID .. "_" .. seq_counter .. ".lrc"
    local f = io.open(path, "wb")
    if not f then return false end
    f:write(lrc_text)
    f:close()
    table.insert(temp_files, path)
    mp.commandv("sub-add", path, "select")
    return true
end

local function curl_json_async(url, on_done)
    mp.command_native_async({
        name = "subprocess",
        args = { "curl", "-sSL", "-m", "6", "-A", USER_AGENT, url },
        capture_stdout = true,
        capture_stderr = false,
        playback_only = true,
    }, function(success, result)
        if not success or not result or result.status ~= 0 or not result.stdout then
            on_done(nil)
            return
        end
        local data = utils.parse_json(result.stdout)
        on_done(data)
    end)
end

local function words_match(haystack, needle)
    local hl = haystack:lower()
    local matched, total = 0, 0
    for w in needle:lower():gmatch("[%w\128-\255]+") do
        if #w >= 3 then
            total = total + 1
            if hl:find(w, 1, true) then
                matched = matched + 1
            end
        end
    end
    if total == 0 then return true end
    return matched >= total
end

local function item_matches(item, expected_title, expected_artist, expected_dur)
    if type(item) ~= "table" then return false end
    if type(item.syncedLyrics) ~= "string" or item.syncedLyrics == "" then return false end
    if expected_dur and type(item.duration) == "number" then
        if math.abs(item.duration - expected_dur) > 15 then
            return false
        end
    end
    local cand_all = (tostring(item.artistName or "") .. " " .. tostring(item.trackName or ""))
    if not words_match(tostring(item.trackName or "") .. " " .. cand_all, expected_title) then
        return false
    end
    if expected_artist and expected_artist ~= "" then
        if not words_match(cand_all, expected_artist) then
            return false
        end
    end
    return true
end

local function search_fallback(query, expected_key, expected_title, expected_artist, expected_dur)
    local url = "https://lrclib.net/api/search?q=" .. url_encode(query)
    curl_json_async(url, function(data)
        if last_key ~= expected_key or type(data) ~= "table" then return end
        for _, item in ipairs(data) do
            if item_matches(item, expected_title, expected_artist, expected_dur) then
                apply_lrc(item.syncedLyrics)
                return
            end
        end
    end)
end

local function fetch_lyrics()
    local title = mp.get_property("media-title") or mp.get_property("filename/no-ext") or ""
    if title == "" or title:match("^https?://") or title:match("^ytdl://") then
        return
    end

    local cleaned = clean_title(title)
    if cleaned == "" or #cleaned < 3 then return end
    if cleaned == last_key then return end
    last_key = cleaned

    local meta_artist, dur = get_track_artist_and_duration()
    local artist, track = cleaned:match("^(.-)%s+%-%s+(.+)$")
    if not artist then
        artist = meta_artist
        track = cleaned
    end

    if artist and artist ~= "" and track and #artist >= 2 and #track >= 2 then
        local url = "https://lrclib.net/api/get?artist_name=" .. url_encode(artist) .. "&track_name=" .. url_encode(track)
        if dur and dur > 0 then
            url = url .. "&duration=" .. tostring(dur)
        end
        local q_full = artist .. " " .. track
        curl_json_async(url, function(data)
            if last_key ~= cleaned then return end
            if type(data) == "table" and type(data.syncedLyrics) == "string" and data.syncedLyrics ~= "" then
                if not dur or type(data.duration) ~= "number" or math.abs(data.duration - dur) <= 15 then
                    apply_lrc(data.syncedLyrics)
                    return
                end
            end
            search_fallback(q_full, cleaned, track, artist, dur)
        end)
    else
        search_fallback(cleaned, cleaned, cleaned, "", dur)
    end
end

mp.register_event("file-loaded", fetch_lyrics)

mp.register_event("shutdown", function()
    for _, path in ipairs(temp_files) do
        os.remove(path)
    end
end)
