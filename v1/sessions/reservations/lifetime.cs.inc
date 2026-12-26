        // Cross-actor Stop is allowed while a synchronous guard or effect runs.
        // The public ledger stays non-reentrant. Defer only the exact receipt,
        // never a lookup by actor alone that could cancel a replacement.
        HashSet<Interaction> withdrawals;
        internal bool CanEnterDialogue(long tick) => !inside && tick >= now;

        internal void ReleaseOwned(Interaction item)
        {
            if (inside) (withdrawals ??= new HashSet<Interaction>()).Add(item);
            else Cancel(item);
        }

        void LeaveCallback()
        {
            inside = false;
            if (withdrawals == null || withdrawals.Count == 0) return;
            foreach (var item in withdrawals) Cancel(item);
            withdrawals.Clear();
        }