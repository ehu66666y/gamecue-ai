        internal bool CanEnterDialogue(long tick) => !inCallback && ledger.CanEnterDialogue(tick);

        internal bool Owns(ScopedTurn ticket) =>
            ticket != null && Current == ticket && receipt != null && receipt.Token == ticket.Token &&
            (receipt.State == "preview" || receipt.State == "running");

        internal bool LimitPreview(long until) =>
            !inCallback && Owns(Current) && receipt.LimitPreview(until);