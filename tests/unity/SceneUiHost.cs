#if GAMECUE_UI_HOST
// Minimal Mono host for the real companion and managed planner. No rendering,
// lifecycle callbacks or native engine code. The editor build uses Unity's API.
using System;

static class SceneUiHost
{
    public static void Main()
    {
        Console.WriteLine("Scene UI managed host (simulated transforms and clock)");
        GameCueSceneUiSmoke.Run();
    }
}

namespace UnityEngine
{
    public class DisallowMultipleComponent : Attribute { }
    public class AddComponentMenu : Attribute { public AddComponentMenu(string name) { } }
    public class TooltipAttribute : Attribute { public TooltipAttribute(string text) { } }
    public class RangeAttribute : Attribute { public RangeAttribute(int min, int max) { } }
    public class Object { public static void DestroyImmediate(GameObject obj) => obj.SetActive(false); }
    public class MonoBehaviour : Object
    {
        public GameObject gameObject;
        public Transform transform => gameObject.transform;
        public bool isActiveAndEnabled => gameObject.activeInHierarchy;
    }
    public class GameObject : Object
    {
        public readonly Transform transform;
        public bool activeInHierarchy { get; private set; } = true;
        public GameObject(string name) => transform = new Transform { gameObject = this };
        public void SetActive(bool active) => activeInHierarchy = active;
        public T AddComponent<T>() where T : MonoBehaviour, new() => new T { gameObject = this };
    }
    public class Transform
    {
        public GameObject gameObject;
        public Vector3 position;
        public void SetParent(Transform parent, bool worldPositionStays) { }
    }
    public readonly struct Vector3
    {
        public readonly float x, y, z;
        public Vector3(float x, float y, float z) { this.x = x; this.y = y; this.z = z; }
        public static Vector3 zero => default;
        public static float Distance(Vector3 a, Vector3 b)
        {
            float x = a.x - b.x, y = a.y - b.y, z = a.z - b.z;
            return (float)Math.Sqrt(x*x + y*y + z*z);
        }
    }
    public static class Mathf { public static int Clamp(int n, int min, int max) => Math.Max(min, Math.Min(max, n)); }
    public static class Time { public static int frameCount; }
    public static class Debug { public static void Log(string text) => Console.WriteLine(text); }
    public class TextAsset { public string text; }
    public static class Application
    {
        public static bool isPlaying => false;
        public static string streamingAssetsPath => throw new InvalidOperationException("Unexpected asset access.");
    }
    public static class JsonUtility
    {
        public static T FromJson<T>(string text) => throw new InvalidOperationException("Unexpected JSON asset.");
    }
}
#endif
