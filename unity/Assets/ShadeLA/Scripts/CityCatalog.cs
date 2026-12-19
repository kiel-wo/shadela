using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace ShadeLA
{
    // The cities on the globe. Live cities have an analysed district: the home city's (Los
    // Angeles, Pacoima) district.json is built into the scenes; any other built-in live city is
    // Resources/Districts/<key>.json, exported by the same pipeline with its own config
    // (analysis/config/aoi_<key>.yaml). Its images sit in Resources/Districts/<key>/. The choice made on the
    // globe carries into the district scene through Selected / SelectedJson.
    // Places analysed from the app's ANALYZE button (CityAnalysis) are live too: their
    // district.json and city.json sit in <app data>/Cities/<key> and are read at start.
    public static class CityCatalog
    {
        public class City
        {
            public string Key, Name, District;
            public float Lat, Lon;   // the district's centre for live cities
            public bool Live;
            public string Dir;   // a place analysed from the app: its folder, else null
            public string Label => Live && District != Name ? $"{Name} — {District}" : Name;
            // "Pacoima, Los Angeles"; a place analysed from the app is named once ("Phoenix").
            public string Place => District == null || District == Name ? Name : $"{District}, {Name}";
        }

        // The city whose district is built into the scenes (index 0 on the globe).
        public const string HomeKey = "la";
        public static City Home => All[0];

        static readonly City[] BuiltIn =
        {
            new City { Key = HomeKey, Name = "Los Angeles", District = "Pacoima", Lat = 34.275f, Lon = -118.413f, Live = true },
            new City { Key = "sandiego", Name = "San Diego", Lat = 32.72f, Lon = -117.16f },
            new City { Key = "riverside", Name = "Riverside", Lat = 33.95f, Lon = -117.40f },
            new City { Key = "lasvegas", Name = "Las Vegas", Lat = 36.17f, Lon = -115.14f },
            new City { Key = "phoenix", Name = "Phoenix", Lat = 33.45f, Lon = -112.07f },
            new City { Key = "tucson", Name = "Tucson", Lat = 32.22f, Lon = -110.97f },
            new City { Key = "fresno", Name = "Fresno", Lat = 36.74f, Lon = -119.79f },
            new City { Key = "sacramento", Name = "Sacramento", Lat = 38.58f, Lon = -121.49f },
            new City { Key = "sanjose", Name = "San Jose", Lat = 37.34f, Lon = -121.89f },
        };

        // Built-in cities, then places analysed from the app. One analysed where a "coming soon"
        // city is takes its place (same index, now live).
        static City[] s_all;
        public static City[] All => s_all ??= LoadAll();

        public static string UserDir => Path.Combine(Application.persistentDataPath, "Cities");

        [System.Serializable] class CityFile { public string key, name, district; public float lat, lon; }

        static City[] LoadAll()
        {
            var list = new List<City>(BuiltIn);
            if (Directory.Exists(UserDir))
                foreach (var dir in Directory.GetDirectories(UserDir))
                {
                    var c = ReadUser(dir);
                    if (c != null) Place(list, c);
                }
            return list.ToArray();
        }

        static City ReadUser(string dir)
        {
            string meta = Path.Combine(dir, "city.json");
            if (!File.Exists(meta) || !File.Exists(Path.Combine(dir, "district.json"))) return null;
            try
            {
                var f = JsonUtility.FromJson<CityFile>(File.ReadAllText(meta));
                if (f == null || string.IsNullOrEmpty(f.key)) return null;
                return new City { Key = f.key, Name = f.name, District = f.district ?? f.name, Lat = f.lat, Lon = f.lon, Live = true, Dir = dir };
            }
            catch (System.Exception) { return null; }
        }

        static void Place(List<City> list, City c)
        {
            int i = list.FindIndex(x => x.Key == c.Key);
            if (i >= 0 && !list[i].Live) list[i] = c;
            else if (i < 0) list.Add(c);
        }

        // A place the pipeline just finished: read it and list it. Null if its files are not there.
        public static City AddUser(string dir)
        {
            var c = ReadUser(dir);
            if (c == null) return null;
            var list = new List<City>(All);
            Place(list, c);
            s_all = list.ToArray();
            _parsed.Remove(c.Key);
            return System.Array.Find(s_all, x => x.Key == c.Key);
        }

        // Self-test only: drop a place added with AddUser (built-in cities come back as they were).
        public static void RemoveUser(City c)
        {
            var list = new List<City>(All);
            int i = list.IndexOf(c);
            if (i < 0) return;
            var builtIn = System.Array.Find(BuiltIn, x => x.Key == c.Key);
            if (builtIn != null) list[i] = builtIn; else list.RemoveAt(i);
            s_all = list.ToArray();
            _parsed.Remove(c.Key);
        }

        // The city chosen on the globe; null until one is chosen (the district scene then shows the home city).
        public static City Selected { get; private set; }
        public static string SelectedJson { get; private set; }

        public static bool HomeSelected => Selected == null || Selected.Key == HomeKey;

        // A city's district.json text: the home city's from the scene's own asset, the others from Resources.
        public static string Json(City city, TextAsset home)
        {
            if (city.Dir != null)
            {
                string path = Path.Combine(city.Dir, "district.json");
                return File.Exists(path) ? File.ReadAllText(path) : null;
            }
            return city.Key == HomeKey ? home.text : Resources.Load<TextAsset>("Districts/" + city.Key)?.text;
        }

        // Each live city's district, parsed once, for its trust badge on the globe.
        static readonly System.Collections.Generic.Dictionary<string, DistrictData> _parsed =
            new System.Collections.Generic.Dictionary<string, DistrictData>();

        public static DistrictData Data(City city, TextAsset home)
        {
            if (!city.Live) return null;
            if (_parsed.TryGetValue(city.Key, out var d)) return d;
            var json = Json(city, home);
            d = json == null ? null : DistrictData.FromJson(json);
            _parsed[city.Key] = d;
            return d;
        }

        public static void Select(City city, string json)
        {
            Selected = city;
            SelectedJson = json;
        }
    }
}
