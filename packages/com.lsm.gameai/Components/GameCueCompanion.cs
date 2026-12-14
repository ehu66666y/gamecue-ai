using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using UnityEngine;

namespace LSM.GameAI.Unity
{
    // A room host. No execution is inferred from the language model or from a replay.
    [DisallowMultipleComponent, AddComponentMenu("GameCue AI/Companion")]
    public sealed class GameCueCompanion : MonoBehaviour
    {
        public string actor = "mei";
        public Transform player, red, blue, door, stove;
        public bool experimental, autoLoadModels = true, chinese;
        [Tooltip("Use grounded turns. Takes precedence over Experimental (Scoped).")]
        public bool grounded;
        [Tooltip("Opt in to Scene for requests and corrections involving visible room objects. " +
            "New input stops the previous action. Confirm each new choice. Overrides Grounded and Experimental.")]
        public bool sceneTurns;
        public TurnPolicy Policy
        {
            get => sceneTurns ? TurnPolicy.Scene : grounded ? TurnPolicy.Grounded :
                experimental ? TurnPolicy.Scoped : TurnPolicy.Standard;
            set
            {
                if (value != TurnPolicy.Scene && value != TurnPolicy.Grounded &&
                    value != TurnPolicy.Scoped && value != TurnPolicy.Standard)
                    throw new ArgumentOutOfRangeException(nameof(value));
                // Revoke immediately, even when two switches happen before Update.
                if (value != Policy) turns?.Invalidate();
                sceneTurns = value == TurnPolicy.Scene;
                grounded = value == TurnPolicy.Grounded;
                experimental = value == TurnPolicy.Scoped;
            }
        }
        internal bool RequiresFreshConfirmation => Policy == TurnPolicy.Grounded || Policy == TurnPolicy.Scene;
        [Range(10, 3000)] public int reviewBudgetMs = 150;
        public TextAsset dialogue;
        public bool redLocked, wetWood = true;
        public Func<Interaction, string> Check;
        public Func<TurnReview, CancellationToken, Task<string>> Reviewer;
        public event Action<ScopedTurn> Changed;
        public ScopedTurn Current => turns?.Current;
        public string LastInput { get; private set; } = "";
        public string Status => lease ? CompanionModels.Status : "Offline";
        public GameAIClient Client => lease ? CompanionModels.Client : null;
        public Func<Transform, bool> CanPerceive;

        ScopedTurns turns;
        bool lease, language;
        TurnPolicy policy;
        long epoch, revision;
        readonly Transform[] prior = new Transform[6];
        readonly Vector3[] positions = new Vector3[6];
        readonly bool[] seen = new bool[6];
        bool locked, wet;
        TurnContext context;
        string[] offer;
        static readonly string[] Ids = { "red", "blue", "door", "stove" };
        static readonly string[] Verbs = { "bring", "bring", "visit", "light" };
        static readonly string[][] Names = {
            new [] { "red", "scarlet", "红", "红色" }, new [] { "blue", "蓝", "蓝色" },
            new [] { "door", "entrance", "exit", "门", "门口" },
            new [] { "stove", "wood", "fire", "fireplace", "柴", "火炉", "炉", "火" }
        };

        void OnEnable()
        {
            if (!Application.isPlaying) return;
            if (autoLoadModels) { CompanionModels.Acquire(); lease = true; }
            Prepare();
        }

        void OnDisable()
        {
            Stop();
            turns = null;
            if (lease) { lease = false; CompanionModels.Release(); }
        }

        public static ObservedItem Describe(string id, long generation, float distance)
        {
            int i = Array.IndexOf(Ids, id);
            if (i < 0) throw new ArgumentException("Unknown room object.");
            return new ObservedItem(id, generation, id, new[] { Verbs[i] }, Array.Empty<string>(), Names[i], distance);
        }

        public Transform Resolve(string id)
        {
            switch (id) {
                case "red": return red;
                case "blue": return blue;
                case "door": return door;
                case "stove": return stove;
                default: return null;
            }
        }

        Transform Slot(int i) => i == 4 ? player : i == 5 ? transform : Resolve(Ids[i]);

        // Rebuild only on change. Confirmation always resamples the authoritative scene.
        TurnContext Observe()
        {
            bool dirty = context == null || locked != redLocked || wet != wetWood || context.Actor != actor;
            locked = redLocked;
            wet = wetWood;
            for (int i = 0; i < prior.Length; i++)
            {
                var t = Slot(i);
                bool visible = t != null && t.gameObject.activeInHierarchy &&
                    (i >= 4 || CanPerceive == null || CanPerceive(t));
                var p = visible ? t.position : Vector3.zero;
                if (!ReferenceEquals(prior[i], t) || seen[i] != visible || !positions[i].Equals(p)) dirty = true;
                prior[i] = t;
                seen[i] = visible;
                positions[i] = p;
            }
            if (!dirty) return context;
            revision++;
            var items = new List<ObservedItem>();
            var distances = new Dictionary<string, float>(StringComparer.Ordinal);
            var horizontal = new Dictionary<string, float>(StringComparer.Ordinal);
            var available = new List<string>();
            for (int i = 0; i < Ids.Length; i++)
            {
                if (!seen[i]) continue;
                string id = Ids[i];
                items.Add(Describe(id, revision, Vector3.Distance(positions[i], positions[5])));
                horizontal.Add(id, positions[i].x);
                if (seen[4]) distances.Add(id, Vector3.Distance(positions[i], positions[4]));
                if (Verbs[i] == "bring") available.Add(id);
            }
            offer = available.ToArray();
            return context = new TurnContext(actor, revision, items.ToArray(), distances, horizontal, !redLocked);
        }

        // A read-only snapshot for trusted tools. No model or ledger is mutated.
        public TurnContext CaptureContext() => Observe();

        public void Prepare()
        {
            turns?.Invalidate();
            context = null;
            LastInput = "";
            policy = Policy;
            language = chinese;
            SideDialogue chat = null;
            if (dialogue != null)
                chat = new SideDialogue(JsonUtility.FromJson<DialogueCatalog>(dialogue.text), chinese ? 0 : 1);
            var review = Reviewer;
            if (review == null && lease) review = CompanionModels.Review;
            turns = new ScopedTurns(new InteractionSession(++epoch),
                policy, chat, review, Mathf.Clamp(reviewBudgetMs, 10, 3000));
            var live = Observe();
            if (offer.Length != 0) turns.Begin(live, Time.frameCount, "bring", offer);
            Changed?.Invoke(Current);
        }

        bool ModeChanged => policy != Policy || language != chinese;
        public void Submit(string text)
        {
            if (!isActiveAndEnabled || (!RequiresFreshConfirmation && string.IsNullOrWhiteSpace(text))) return;
            if (turns == null || ModeChanged) Prepare();
            var previous = context;
            var live = Observe();
            var tick = Time.frameCount;
            var prior = turns.Poll(live, tick);
            if (previous != live || prior == null || prior.Route == "stale" ||
                prior.Route == "cancel" || prior.Route == "failed" || prior.Route == "succeeded" ||
                prior.Route == "blocked")
            {
                turns.Invalidate();
                if (offer.Length > 0) turns.Begin(live, tick, "bring", offer);
            }
            else if (!prior.CanConfirm && prior.Route != "running" && prior.Verb.Length != 0)
            {
                // Give the new answer a full interval even on the last frame of
                // a question or aside. Ask handles previews and interruptions.
                var ids = prior.Verb == "bring" ? offer :
                    live.Items.Where(i => i.Verbs.Contains(prior.Verb)).Select(i => i.Id).ToArray();
                turns.Begin(live, tick, prior.Verb, ids);
            }
            LastInput = text ?? "";
            turns.Ask(text, live, tick);
            Changed?.Invoke(Current);
        }

        void Update()
        {
            if (ModeChanged) { Prepare(); return; }
            var before = Current;
            if (before == null || (before.Route != "pending" && !before.CanConfirm && before.Route != "running")) return;
            var next = turns.Poll(Observe(), Time.frameCount);
            if (next != before) Changed?.Invoke(next);
        }

        string Validate(Interaction interaction)
        {
            string id = interaction.Target.Id;
            var t = Resolve(id);
            if (t == null || !t.gameObject.activeInHierarchy) return "missing";
            if (id == "red" && redLocked) return "locked";
            if (id == "stove" && wetWood) return "wet";
            return Check == null ? "" : Check(interaction);
        }

        public bool Confirm() => Confirm(Current);
        public bool Confirm(ScopedTurn ticket)
        {
            if (turns == null || ModeChanged || !isActiveAndEnabled || ticket == null) return false;
            bool ok = turns.Confirm(ticket, Observe(), Time.frameCount, Validate);
            Changed?.Invoke(Current);
            return ok;
        }

        public bool Complete(ScopedTurn ticket, Func<Interaction, bool> applyAndVerify)
        {
            if (turns == null || ticket == null || ModeChanged || !isActiveAndEnabled || applyAndVerify == null) return false;
            bool ok = turns.Settle(ticket, Observe(), Time.frameCount, Validate, applyAndVerify);
            Changed?.Invoke(Current);
            return ok;
        }

        public void Stop()
        {
            turns?.Invalidate();
            Changed?.Invoke(null);
        }
    }

    // One resident pair for all enabled companions. Scene calls run on Unity's main thread.
    internal static class CompanionModels
    {
        static int users;
        static NativeBundleRuntime backend;
        static CancellationTokenSource pending;
        static Task closing = Task.CompletedTask;
        internal static string Status { get; private set; } = "Offline";
        internal static GameAIClient Client { get; private set; }
        static volatile NativeBundleRuntime ready;

        internal static Task<string> Review(TurnReview query, CancellationToken token)
        {
            var adapter = ready;
            return adapter == null ? Task.FromResult("") : adapter.ReviewAsync(query, token);
        }

        internal static void Acquire()
        {
            if (++users != 1) return;
            Status = "Loading";
            pending = new CancellationTokenSource();
            _ = Load(pending.Token);
        }

        static async Task Load(CancellationToken token)
        {
            try
            {
                await closing;
                token.ThrowIfCancellationRequested();
                string directory = Path.Combine(Application.streamingAssetsPath, "gamecue");
                string path = Path.Combine(directory, "bundle.json");
                if (!File.Exists(path) || !NativeBundleRuntime.IsAvailable) { Status = "Offline"; return; }
                if (new FileInfo(path).Length > 16384) { Status = "Invalid manifest"; return; }
                var pack = JsonUtility.FromJson<GameBundle>(File.ReadAllText(path));
                backend = new NativeBundleRuntime();
                var client = await pack.OpenAsync(directory, backend, token: token);
                token.ThrowIfCancellationRequested();
                Client = client;
                Status = client.Tier.ToString();
                if (client.Tier != DeploymentTier.Offline) ready = backend;
            }
            catch (OperationCanceledException) { }
            catch (Exception ex)
            {
                if (!token.IsCancellationRequested) Status = "Offline · " + ex.GetType().Name;
            }
        }

        internal static void Release()
        {
            if (--users > 0) return;
            ready = null;
            Client = null;
            pending?.Cancel();
            pending?.Dispose();
            pending = null;
            Status = "Offline";
            if (backend != null) closing = backend.CloseAsync();
            backend = null;
        }
    }
}
