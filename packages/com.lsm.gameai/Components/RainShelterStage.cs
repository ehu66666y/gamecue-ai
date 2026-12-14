using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace LSM.GameAI.Unity
{
    // All geometry, the camera, collider, materials and chime belong to one disposable subtree.
    internal sealed class RainShelterStage : IDisposable
    {
        internal const int Layer = 30;
        const float ScreenZ = -.35f;
        readonly GameObject root;
        readonly Transform mei, heading, screen, bell;
        readonly Mesh rain;
        readonly Vector3[] streaks = new Vector3[128];
        float elapsed;
        readonly Shader shader;
        readonly Dictionary<int, Material> paints = new Dictionary<int, Material>();
        readonly Umbrella[] umbrellas = new Umbrella[2];
        readonly AudioSource audio;
        readonly AudioClip clip;
        long generation;
        internal readonly Camera Camera;
        internal readonly GameCueSensor Sensor;
        internal bool Closed { get; private set; }
        internal bool Turned { get; private set; }
        internal bool Far { get; private set; }
        internal bool Permitted { get; set; } = true;
        internal int OpenCount => (umbrellas[0].Open ? 1 : 0) + (umbrellas[1].Open ? 1 : 0);

        internal RainShelterStage(Transform host, Shader paint)
        {
            shader = paint != null && paint.isSupported ? paint : FindPaint();
            if (shader == null || (!shader.isSupported && SystemInfo.graphicsDeviceType != GraphicsDeviceType.Null))
                throw new InvalidOperationException("Assign an unlit color shader for this render pipeline.");
            root = Node("Rain Shelter · live", host, Vector3.zero).gameObject;
            try
            {
                Camera = Node("Audience", root.transform, new Vector3(0, 15.8f, -10.5f)).gameObject.AddComponent<Camera>();
                Camera.transform.LookAt(root.transform.TransformPoint(0, 0, -.5f), root.transform.up);
                Camera.orthographic = true;
                Camera.nearClipPlane = .3f;
                Camera.farClipPlane = 40;
                Camera.clearFlags = CameraClearFlags.SolidColor;
                Camera.backgroundColor = Tint(0x193339);
                Camera.depth = 50;
                Camera.cullingMask = 1 << Layer;
                rain = BuildRain();
                BuildPier();
                screen = BuildScreen();
                bell = BuildBell();
                mei = BuildMei();
                heading = Node("Facing", mei, Vector3.zero);
                foreach (float side in new[] { -1f, 1f })
                    Rod(heading, new Vector3(.32f * side, .06f, .98f), new Vector3(0, .06f, 1.32f), .072f, 0xffdd82);
                Sensor = Node("Eyes", mei, new Vector3(0, 1.36f, 0)).gameObject.AddComponent<GameCueSensor>();
                Sensor.sightRange = 8;
                Sensor.hearingRange = 9;
                Sensor.fieldOfView = 94;
                Sensor.occluders = 1 << Layer;
                if (Application.isPlaying && !Application.isBatchMode)
                {
                    if (Object.FindObjectOfType<AudioListener>() == null) Camera.gameObject.AddComponent<AudioListener>();
                    audio = bell.gameObject.AddComponent<AudioSource>();
                    audio.playOnAwake = false;
                    audio.spatialBlend = 0;
                    clip = BellTone();
                }
                Reset();
            }
            catch { Dispose(); throw; }
        }

        internal static Shader FindPaint()
        {
            var pipeline = GraphicsSettings.currentRenderPipeline;
            var name = pipeline == null ? "" : pipeline.GetType().Name;
            string path = name.Contains("Universal") ? "Universal Render Pipeline/Unlit" :
                name.Contains("HDRenderPipeline") ? "HDRP/Unlit" : "Unlit/Color";
            var preferred = Shader.Find(path);
            if (preferred != null && preferred.isSupported) return preferred;
            return pipeline == null ? Shader.Find("Standard") : pipeline.defaultShader;
        }

        static Color32 Tint(int rgb) => new Color32((byte)(rgb >> 16), (byte)((rgb >> 8) & 255), (byte)(rgb & 255), 255);

        Material Paint(int rgb)
        {
            if (paints.TryGetValue(rgb, out var mat)) return mat;
            mat = new Material(shader) { name = "Rain " + rgb.ToString("X6"), hideFlags = HideFlags.DontSave };
            paints.Add(rgb, mat);
            foreach (string key in new[] { "_Color", "_BaseColor", "_UnlitColor" })
                if (mat.HasProperty(key)) mat.SetColor(key, Tint(rgb));
            if (mat.HasProperty("_EmissionColor"))
            {
                mat.EnableKeyword("_EMISSION");
                mat.SetColor("_EmissionColor", Tint(rgb));
            }
            return mat;
        }

        static Transform Node(string name, Transform parent, Vector3 point)
        {
            var t = new GameObject(name) { layer = Layer }.transform;
            t.SetParent(parent, false);
            t.localPosition = point;
            return t;
        }

        Transform Shape(Transform parent, PrimitiveType kind, Vector3 at, Vector3 size, int color)
        {
            var go = GameObject.CreatePrimitive(kind);
            go.layer = Layer;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = at;
            go.transform.localScale = size;
            // Decorative geometry, including Mei and the two targets, must not block the sensor.
            var collider = go.GetComponent<Collider>();
            if (collider != null) { collider.enabled = false; Release(collider); }
            var renderer = go.GetComponent<Renderer>();
            renderer.sharedMaterial = Paint(color);
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            return go.transform;
        }

        Transform Box(Transform p, float x, float y, float z, float w, float h, float d, int color) =>
            Shape(p, PrimitiveType.Cube, new Vector3(x, y, z), new Vector3(w, h, d), color);

        void Rod(Transform parent, Vector3 a, Vector3 b, float diameter, int color)
        {
            var t = Shape(parent, PrimitiveType.Cylinder, (a + b) * .5f,
                new Vector3(diameter, (b - a).magnitude * .5f, diameter), color);
            t.localRotation = Quaternion.FromToRotation(Vector3.up, b - a);
        }

        Mesh BuildRain()
        {
            // One decorative mesh beyond the edge of the shelter. No physics or random state.
            var drops = Node("Rain", root.transform, Vector3.zero);
            var mesh = new Mesh { name = "Rain", hideFlags = HideFlags.DontSave };
            var indices = new int[streaks.Length];
            for (int i = 0; i < indices.Length; ++i) indices[i] = i;
            mesh.vertices = streaks;
            mesh.SetIndices(indices, MeshTopology.Lines, 0);
            mesh.bounds = new Bounds(Vector3.zero, new Vector3(22, 12, 12));
            drops.gameObject.AddComponent<MeshFilter>().sharedMesh = mesh;
            var surface = drops.gameObject.AddComponent<MeshRenderer>();
            surface.sharedMaterial = Paint(0x486d71);
            surface.shadowCastingMode = ShadowCastingMode.Off;
            return mesh;
        }

        void BuildPier()
        {
            var pier = Node("Cedar deck", root.transform, Vector3.zero);
            Box(pier, 0, -.25f, -.65f, 8.5f, .38f, 8.96f, 0x492f28);
            for (int i = 0; i < 20; ++i)
                Box(pier, 0, -.05f, -4.9f + i * .447f, 8.48f, .1f, .432f,
                    i % 4 == 0 ? 0x957052 : i % 3 == 0 ? 0xa97c58 : 0xa37b57);
            foreach (float x in new[] { -3.45f, 3.45f })
            {
                Box(pier, x, 1.55f, ScreenZ, .21f, 3.1f, .27f, 0x563a30);
                Box(pier, x, .12f, ScreenZ, .46f, .24f, .5f, 0x36484a);
                Box(pier, x, 2.77f, ScreenZ, .26f, .1f, .31f, 0xdaae68);
                Box(pier, x, .02f, -.55f, .07f, .03f, 8.7f, 0x73513d);
            }
            Box(pier, 0, 3.15f, ScreenZ, 7.55f, .16f, .39f, 0x65402d);
            Box(pier, 0, 3.26f, ScreenZ, 7.8f, .09f, .46f, 0x315b58);
            // Paired brass markers show the near and far observation points.
            foreach (float z in new[] { -1.95f, -4f })
                Shape(pier, PrimitiveType.Cylinder, new Vector3(0, .012f, z),
                    new Vector3(1.07f, .01f, 1.07f), 0xd1a069);
        }

        Transform BuildScreen()
        {
            var panel = Node("Bamboo screen", root.transform, Vector3.zero);
            Box(panel, 0, 0, 0, 6.49f, 2.43f, .08f, 0x513d2e);
            for (int i = 0; i < 16; i++)
                Box(panel, 0, -1.13f + i * .151f, -.06f, 6.5f, .129f, .05f,
                    i % 3 == 0 ? 0xbb9553 : 0xcfae67);
            foreach (float x in new[] { -2.7f, 2.7f })
                Box(panel, x, 0, -.101f, .057f, 2.43f, .035f, 0x5a493b);
            panel.gameObject.AddComponent<BoxCollider>().size = new Vector3(6.51f, 2.46f, .22f);
            return panel;
        }

        Transform BuildBell()
        {
            var point = Node("Chime", root.transform, new Vector3(-2.84f, 1.42f, 2.15f));
            Rod(point, new Vector3(0, -1.42f, 0), new Vector3(0, .23f, 0), .054f, 0x614536);
            Shape(point, PrimitiveType.Sphere, Vector3.zero, new Vector3(.23f, .22f, .23f), 0xf0ca70);
            return point;
        }

        Transform BuildMei()
        {
            var person = Node("Mei", root.transform, Vector3.zero);
            Shape(person, PrimitiveType.Cylinder, new Vector3(0, .038f, 0),
                new Vector3(.83f, .012f, .83f), 0x523e35);
            Shape(person, PrimitiveType.Capsule, new Vector3(0, .68f, 0), new Vector3(.57f, .53f, .49f), 0x165c54);
            Shape(person, PrimitiveType.Sphere, new Vector3(0, 1.32f, .045f), Vector3.one * .53f, 0xf2c991);
            Shape(person, PrimitiveType.Sphere, new Vector3(0, 1.4f, -.054f), Vector3.one * .55f, 0x29293a);
            Shape(person, PrimitiveType.Sphere, new Vector3(0, 1.61f, -.23f), Vector3.one * .24f, 0x212436);
            Shape(person, PrimitiveType.Cylinder, new Vector3(0, 1.11f, 0), new Vector3(.52f, .064f, .52f), 0xf5bd55);
            foreach (float side in new[] { -1f, 1f })
            {
                Rod(person, new Vector3(.18f * side, .97f, .015f), new Vector3(.32f * side, .61f, .07f), .17f, 0x247a6d);
                Rod(person, new Vector3(.12f * side, .13f, 0), new Vector3(.12f * side, .49f, 0), .18f, 0x223d41);
                Shape(person, PrimitiveType.Sphere, new Vector3(.095f * side, 1.34f, .29f), Vector3.one * .043f, 0x333122);
            }
            return person;
        }

        internal void FrameCamera(Rect rect)
        {
            Camera.rect = rect;
            float aspect = (rect.width * Screen.width) / Mathf.Max(1f, rect.height * Screen.height);
            Camera.orthographicSize = Mathf.Max(4.75f, 4.85f / Mathf.Max(.1f, aspect));
        }

        internal void SetVisible(bool visible) => root.SetActive(visible);

        internal void Pose(bool closed, bool turned, bool far)
        {
            Closed = closed;
            Turned = turned;
            Far = far;
            screen.localPosition = new Vector3(0, closed ? 1.4f : 2.92f, ScreenZ);
            screen.localScale = new Vector3(1, closed ? 1 : .08f, 1);
            mei.localPosition = new Vector3(0, 0, far ? -4f : -1.95f);
            mei.localRotation = Quaternion.Euler(0, turned ? 180 : 0, 0);
            heading.localScale = new Vector3(1, 1, turned ? .68f : 1);
        }

        internal void Reset()
        {
            Permitted = true;
            Pose(true, false, false);
            Replace("red");
            Replace("blue");
        }

        internal void Replace(string id)
        {
            int slot = id == "blue" ? 1 : 0;
            umbrellas[slot]?.Dispose();
            umbrellas[slot] = new Umbrella(this, slot == 0, ++generation);
        }

        bool Allowed(Umbrella u) => Permitted && u.Available;

        internal object Resolve(string id)
        {
            foreach (var u in umbrellas)
                if (u.Item.Id == id && Allowed(u)) return u.Marker;
            return null;
        }

        internal PerceptionFrame Scan(RainShelterSession room, bool pulse)
        {
            // Unity may defer a transform or collider change until the next fixed update.
            Physics.SyncTransforms();
            var permitted = new List<ObservedItem>(2);
            var targets = new List<Transform>(2);
            foreach (var u in umbrellas)
                if (Allowed(u)) { permitted.Add(u.Item); targets.Add(u.Marker); }
            return Sensor.Scan(room.Senses, RainShelterSession.Actor, room.Epoch, room.Revision,
                room.Tick, room.Sequence, permitted.ToArray(), targets.ToArray(),
                pulse ? new[] { bell.position } : null);
        }

        internal bool Apply(Interaction action)
        {
            foreach (var u in umbrellas)
                if (u.Item.Id == action.Target.Id && u.Item.Generation == action.Target.Generation &&
                    action.Verb == "open" && Allowed(u) && Sensor.CanSee(u.Marker))
                {
                    u.Open = true;
                    return true;
                }
            return false;
        }

        internal void Animate(float delta)
        {
            foreach (var u in umbrellas) u.Animate(delta);
            elapsed = (elapsed + delta) % 60;
            for (int i = 0; i < streaks.Length / 2; i++)
            {
                float y = 5 - (i * 1.383f + elapsed * (5 + i % 4)) % 6;
                float x = (4.7f + i * .937f % 4) * (i % 2 == 0 ? 1 : -1);
                var head = new Vector3(x - .06f * y, y, i * 2.291f % 10 - 5);
                streaks[i * 2] = head;
                streaks[i * 2 + 1] = head + new Vector3(-.02f, .24f, 0);
            }
            rain.vertices = streaks;
        }

        static AudioClip BellTone()
        {
            const int rate = 24000;
            float[] samples = new float[rate];
            for (int i = 0; i < samples.Length; ++i)
            {
                double t = (double)i / rate;
                samples[i] = (float)(Math.Min(1, t * 160) * Math.Exp(-6 * t) *
                    (.66 * Math.Sin(2 * Math.PI * 784 * t) + .24 * Math.Sin(2 * Math.PI * 1630 * t)));
            }
            var sound = AudioClip.Create("Rain chime", samples.Length, 1, rate, false);
            sound.SetData(samples, 0);
            return sound;
        }

        internal void Ring(Percept pulse)
        {
            if (audio == null || pulse == null) return;
            audio.panStereo = pulse.Direction == "left" ? -.45f : pulse.Direction == "right" ? .45f : 0;
            audio.PlayOneShot(clip, pulse.Strength * .0025f);
        }

        static void Release(Object owned)
        {
            if (owned == null) return;
            if (Application.isPlaying) Object.Destroy(owned);
            else Object.DestroyImmediate(owned);
        }

        public void Dispose()
        {
            if (root != null) root.SetActive(false);
            foreach (var u in umbrellas) u?.Dispose();
            Release(root);
            Release(rain);
            Release(clip);
            foreach (var paint in paints.Values) Release(paint);
            paints.Clear();
        }

        // Ten alternating cloth panels share their ribs. The scalloped hem unfolds
        // only after the ledger has accepted the final live observation.
        sealed class Umbrella : IDisposable
        {
            const int Sides = 40, Rings = 5;
            readonly Transform stand;
            readonly Mesh cloth;
            readonly MeshFilter filter;
            readonly MeshRenderer surface;
            readonly Vector3[] vertices = new Vector3[1 + Sides * Rings];
            float spread;
            internal readonly Transform Marker;
            internal readonly ObservedItem Item;
            internal bool Open;
            internal bool Available => !Open && Marker != null && Marker.gameObject.activeInHierarchy &&
                filter != null && cloth != null && filter.sharedMesh == cloth && surface != null &&
                surface.enabled && !surface.forceRenderingOff;

            internal Umbrella(RainShelterStage stage, bool red, long generation)
            {
                string id = red ? "red" : "blue";
                Item = new ObservedItem(id, generation, id, new[] { "open" }, new[] { "umbrella" });
                stand = Node(id + " · " + generation, stage.root.transform, new Vector3(red ? -1.85f : 1.85f, 0, 2.2f));
                stage.Shape(stand, PrimitiveType.Cylinder, new Vector3(0, .07f, 0),
                    new Vector3(.78f, .07f, .78f), 0x423d3c);
                stage.Rod(stand, new Vector3(0, .15f, 0), new Vector3(0, 2.23f, 0), .063f, 0x503c32);
                stage.Rod(stand, new Vector3(0, 2.13f, 0), new Vector3(0, 2.25f, 0), .09f, 0xf9d691);
                Marker = Node("Canopy", stand, new Vector3(0, 1.48f, 0));
                cloth = new Mesh { name = id + " canopy", hideFlags = HideFlags.DontSave };
                Deform(0);
                var faces = new[] { new List<int>(), new List<int>(), new List<int>() };
                for (int i = 0; i < Sides; ++i)
                    for (int ring = 0; ring < Rings; ++ring)
                    {
                        int outer = 1 + Sides * ring + i;
                        int next = 1 + Sides * ring + (i + 1) % Sides;
                        var band = faces[ring == Rings - 1 ? 2 : (i / 4) % 2];
                        band.Add(ring == 0 ? 0 : outer - Sides);
                        band.Add(outer);
                        band.Add(next);
                        if (ring == 0) continue;
                        band.Add(outer - Sides);
                        band.Add(next);
                        band.Add(next - Sides);
                    }
                cloth.subMeshCount = faces.Length;
                for (int i = 0; i < faces.Length; i++) cloth.SetTriangles(faces[i], i);
                cloth.RecalculateNormals();
                filter = Marker.gameObject.AddComponent<MeshFilter>();
                filter.sharedMesh = cloth;
                surface = Marker.gameObject.AddComponent<MeshRenderer>();
                surface.sharedMaterials = new[] { stage.Paint(red ? 0xd95039 : 0x417eb4),
                    stage.Paint(red ? 0x9e302d : 0x265982), stage.Paint(0xf1ce86) };
                surface.shadowCastingMode = ShadowCastingMode.Off;
            }

            void Deform(float amount)
            {
                vertices[0] = new Vector3(0, .65f, 0);
                for (int i = 0; i < Sides; ++i)
                {
                    float angle = i * Mathf.PI * 2 / Sides;
                    float slack = Mathf.Sin(i % 4 * Mathf.PI / 4);
                    for (int ring = 0; ring < Rings; ++ring)
                    {
                        float t = ring == Rings - 1 ? 1 : (ring + 1) * .238f;
                        float radius = Mathf.Lerp(.23f * Mathf.Sqrt(t) * (1 - .14f * slack),
                            1.15f * t * (1 - .035f * slack * t), amount);
                        float y = .65f - Mathf.Lerp(1.24f * t, (.43f + .09f * slack) * t * t, amount);
                        vertices[1 + Sides * ring + i] = new Vector3(radius * Mathf.Sin(angle), y, radius * Mathf.Cos(angle));
                    }
                }
                cloth.vertices = vertices;
                cloth.RecalculateBounds();
            }

            internal void Animate(float delta)
            {
                if (!Open || spread >= 1) return;
                spread = Mathf.Min(1, spread + delta * 2.6f);
                Deform(Mathf.SmoothStep(0, 1, spread));
                cloth.RecalculateNormals();
            }

            public void Dispose()
            {
                if (stand != null) { stand.gameObject.SetActive(false); Release(stand.gameObject); }
                Release(cloth);
            }
        }
    }
}
