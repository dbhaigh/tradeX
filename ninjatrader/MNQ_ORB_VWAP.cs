#region Using declarations
using System;
using System.ComponentModel;
using System.ComponentModel.DataAnnotations;
using NinjaTrader.Cbi;
using NinjaTrader.Data;
using NinjaTrader.NinjaScript;
using NinjaTrader.NinjaScript.Indicators;
using System.Collections.Generic;
#endregion

// MNQ-ORB-VWAP v1.0 starter.
// Attach to MNQ 5-minute chart; chart time must be Eastern.
// Live order submission is disabled by default. SIM account required by default.
namespace NinjaTrader.NinjaScript.Strategies
{
    public class MNQ_ORB_VWAP : Strategy
    {
        private EMA fast;
        private EMA slow;
        private ATR atr;
        private SMA volAvg;
        private double pv, vol, vwap, orHigh, orLow, sessionCumStart;
        private bool rangeReady, dayHalt;
        private int rangeBars, trades;
        private int pendingSide, pendingBars;
        private double pendingLevel, pendingExtreme;
        private bool liveAccountApproved;
        private int journalId = 0;
        private List<string> eventLog = new List<string>();
        private List<string> newsBlackout = new List<string>();
        private List<string> holidays = new List<string>();

        private const double PointValueUsd = 2.0;
        private const double TickValueUsd = 0.50;

        protected override void OnStateChange()
        {
            if (State == State.SetDefaults)
            {
                Name = "MNQ_ORB_VWAP";
                Description = "15m ORB + VWAP/EMA retest; research-first, live disabled.";
                Calculate = Calculate.OnBarClose;
                EntriesPerDirection = 1;
                EntryHandling = EntryHandling.UniqueEntries;
                StartBehavior = StartBehavior.WaitUntilFlat;
                RealtimeErrorHandling = RealtimeErrorHandling.StopCancelClose;
                IsExitOnSessionCloseStrategy = true;
                ExitOnSessionCloseSeconds = 30;
                BarsRequiredToTrade = 30;

                EnableOrderSubmission = false;
                AllowLiveAccount = false;
                LiveAccountName = "";
                RiskPerTradeUsd = 20;
                DailyLossLimitUsd = 40;
                MaxTradesPerDay = 2;
                VolumeMultiplier = 1.20;
                RewardRisk = 2.0;
                RetestMaxBars = 3;
                RetestToleranceAtr = 0.15;
                StopBufferTicks = 2;
                EntryStart = 94500;
                EntryEnd = 112900;
                ForceFlatTime = 113000;
                RoundTripFeesUsd = 1.50;
                SlippageTicksPerSide = 2;
            }
            else if (State == State.DataLoaded)
            {
                fast = EMA(9);
                slow = EMA(20);
                atr = ATR(14);
                volAvg = SMA(Volume, 20);
                AddChartIndicator(fast);
                AddChartIndicator(slow);
            }
            else if (State == State.Realtime)
            {
                string name = Account == null ? "" : Account.Name;
                bool sim = name.IndexOf("Sim", StringComparison.OrdinalIgnoreCase) >= 0;
                liveAccountApproved = AllowLiveAccount && !String.IsNullOrWhiteSpace(LiveAccountName)
                    && String.Equals(name, LiveAccountName, StringComparison.Ordinal);
                if (!sim && !liveAccountApproved)
                    Print("SAFETY HALT: account is not SIM or explicitly allow-listed.");
            }
        }

        protected override void OnBarUpdate()
        {
            if (BarsInProgress != 0 || CurrentBar < BarsRequiredToTrade) return;
            if (Bars.IsFirstBarOfSession) ResetSession();

            double typical = (High[0] + Low[0] + Close[0]) / 3.0;
            pv += typical * Volume[0];
            vol += Volume[0];
            if (vol > 0) vwap = pv / vol;

            int now = ToTime(Time[0]);
            if (now >= 93000 && now < 94500)
            {
                orHigh = Math.Max(orHigh, High[0]);
                orLow = Math.Min(orLow, Low[0]);
                rangeBars++;
            }
            if (now >= 94500 && rangeBars >= 3) rangeReady = true;

            if (now >= ForceFlatTime)
            {
                if (Position.MarketPosition == MarketPosition.Long) ExitLong("TimeExit", "ORB-L");
                if (Position.MarketPosition == MarketPosition.Short) ExitShort("TimeExit", "ORB-S");
                return;
            }

            double cum = SystemPerformance.AllTrades.TradesPerformance.Currency.CumProfit;
            double dayPnl = cum - sessionCumStart;
            if (dayPnl <= -DailyLossLimitUsd)
            {
                dayHalt = true;
                CancelWorkingOrders();
                if (Position.MarketPosition == MarketPosition.Long) ExitLong("RiskExit", "ORB-L");
                if (Position.MarketPosition == MarketPosition.Short) ExitShort("RiskExit", "ORB-S");
            }
            if (dayHalt || !rangeReady || Position.MarketPosition != MarketPosition.Flat
                || trades >= MaxTradesPerDay || now < EntryStart || now > EntryEnd || InBlackout() || OnHoliday())
                return;

            if (State == State.Realtime && Account != null)
            {
                bool sim = Account.Name.IndexOf("Sim", StringComparison.OrdinalIgnoreCase) >= 0;
                if (!sim && !liveAccountApproved) return;
            }

            double ratio = volAvg[0] > 0 ? Volume[0] / volAvg[0] : 0;
            double slope = slow[0] - slow[3];

            if (pendingSide == 0)
            {
                bool goLong = Close[0] > orHigh && Close[0] > vwap && fast[0] > slow[0]
                    && slope > 0 && ratio >= VolumeMultiplier;
                bool goShort = Close[0] < orLow && Close[0] < vwap && fast[0] < slow[0]
                    && slope < 0 && ratio >= VolumeMultiplier;
                if (goLong) { pendingSide = 1; pendingLevel = orHigh; pendingExtreme = Low[0]; pendingBars = 0; }
                else if (goShort) { pendingSide = -1; pendingLevel = orLow; pendingExtreme = High[0]; pendingBars = 0; }
                return;
            }

            pendingBars++;
            if (pendingBars > RetestMaxBars) { ClearSetup(); return; }
            double tol = atr[0] * RetestToleranceAtr;
            if (pendingSide == 1)
            {
                pendingExtreme = Math.Min(pendingExtreme, Low[0]);
                if (Low[0] <= pendingLevel + tol && Close[0] >= pendingLevel && Close[0] > Open[0])
                    PlaceBracket(1, pendingExtreme - StopBufferTicks * TickSize);
            }
            else
            {
                pendingExtreme = Math.Max(pendingExtreme, High[0]);
                if (High[0] >= pendingLevel - tol && Close[0] <= pendingLevel && Close[0] < Open[0])
                    PlaceBracket(-1, pendingExtreme + StopBufferTicks * TickSize);
            }
        }

        private void PlaceBracket(int side, double stop)
        {
            // Signal-only mode evaluates and logs valid setups without submitting orders.
            if (!EnableOrderSubmission)
            {
                RecordEvent($"SIGNAL at {Close[0]}: {(side > 0 ? "LONG" : "SHORT")}");
                Print("SIGNAL ONLY: " + (side > 0 ? "LONG" : "SHORT")
                    + " at " + Close[0] + " stop " + stop);
                ClearSetup();
                return;
            }

            double entryRef = Close[0];
            double distance = Math.Abs(entryRef - stop);
            double estimated = distance * PointValueUsd
                + 2.0 * SlippageTicksPerSide * TickValueUsd + RoundTripFeesUsd;
            if (distance <= 0 || estimated > RiskPerTradeUsd)
            {
                Print("Rejected by risk budget. Estimated risk USD=" + estimated);
                ClearSetup();
                return;
            }

            double target = entryRef + side * distance * RewardRisk;
            if (side > 0)
            {
                SetStopLoss("ORB-L", CalculationMode.Price, stop, false);
                SetProfitTarget("ORB-L", CalculationMode.Price, target);
                EnterLong(1, "ORB-L");
            }
            else
            {
                SetStopLoss("ORB-S", CalculationMode.Price, stop, false);
                SetProfitTarget("ORB-S", CalculationMode.Price, target);
                EnterShort(1, "ORB-S");
            }
            trades++;
            RecordEvent($"PLACED order id={journalId:D6} side={(side > 0 ? "LONG" : "SHORT")} at {Close[0]}");
            ClearSetup();
        }

        private void ResetSession()
        {
            pv = 0; vol = 0; vwap = 0;
            orHigh = double.MinValue; orLow = double.MaxValue;
            rangeReady = false; rangeBars = 0; trades = 0; dayHalt = false;
            sessionCumStart = SystemPerformance.AllTrades.TradesPerformance.Currency.CumProfit;
            ClearSetup();
        }

        private void ClearSetup()
        {
            pendingSide = 0; pendingBars = 0; pendingLevel = 0; pendingExtreme = 0;
        }

        private void CancelWorkingOrders()
        {
            foreach (Order o in Orders)
                if (o != null && (o.OrderState == OrderState.Working
                    || o.OrderState == OrderState.Accepted || o.OrderState == OrderState.Submitted))
                    CancelOrder(o);
        }

        private void RecordEvent(string message)
        {
            journalId++;
            eventLog.Add($"{journalId:D6}: {message}");
            if (eventLog.Count > 50) eventLog.RemoveAt(0);
        }

        private bool InBlackout()
        {
            var d = DateTimeOffset.Parse(Timestamp);
            return newsBlackout.Contains(d.ToString("yyyy-MM-dd"));
        }

        private bool OnHoliday()
        {
            var d = DateTimeOffset.Parse(Timestamp);
            return holidays.Contains(d.ToString("yyyy-MM-dd"));
        }

        #region User parameters
        [NinjaScriptProperty]
        [Display(Name="Enable order submission", GroupName="Safety", Order=1)]
        public bool EnableOrderSubmission { get; set; }
        [NinjaScriptProperty]
        [Display(Name="Allow live account", GroupName="Safety", Order=2)]
        public bool AllowLiveAccount { get; set; }
        [NinjaScriptProperty]
        [Display(Name="Exact live account name", GroupName="Safety", Order=3)]
        public string LiveAccountName { get; set; }

        [NinjaScriptProperty]
        [Range(1,100)]
        [Display(Name="Risk per trade USD", GroupName="Risk", Order=1)]
        public double RiskPerTradeUsd { get; set; }
        [NinjaScriptProperty]
        [Range(1,1000)]
        [Display(Name="Daily loss limit USD", GroupName="Risk", Order=2)]
        public double DailyLossLimitUsd { get; set; }
        [NinjaScriptProperty]
        [Range(1,10)]
        [Display(Name="Max trades per day", GroupName="Risk", Order=3)]
        public int MaxTradesPerDay { get; set; }

        [NinjaScriptProperty]
        [Display(Name="Volume multiplier", GroupName="Strategy", Order=1)]
        public double VolumeMultiplier { get; set; }
        [NinjaScriptProperty]
        [Display(Name="Reward risk", GroupName="Strategy", Order=2)]
        public double RewardRisk { get; set; }
        [NinjaScriptProperty]
        [Display(Name="Retest max bars", GroupName="Strategy", Order=3)]
        public int RetestMaxBars { get; set; }
        [NinjaScriptProperty]
        [Display(Name="Retest tolerance ATR", GroupName="Strategy", Order=4)]
        public double RetestToleranceAtr { get; set; }
        [NinjaScriptProperty]
        [Display(Name="Stop buffer ticks", GroupName="Strategy", Order=5)]
        public int StopBufferTicks { get; set; }

        [NinjaScriptProperty]
        [Display(Name="Entry start HHmmss", GroupName="Session", Order=1)]
        public int EntryStart { get; set; }
        [NinjaScriptProperty]
        [Display(Name="Entry end HHmmss", GroupName="Session", Order=2)]
        public int EntryEnd { get; set; }
        [NinjaScriptProperty]
        [Display(Name="Force flat HHmmss", GroupName="Session", Order=3)]
        public int ForceFlatTime { get; set; }

        [NinjaScriptProperty]
        [Display(Name="Round trip fees USD", GroupName="Execution", Order=1)]
        public double RoundTripFeesUsd { get; set; }
        [NinjaScriptProperty]
        [Display(Name="Slippage ticks per side", GroupName="Execution", Order=2)]
        public int SlippageTicksPerSide { get; set; }

        [NinjaScriptProperty]
        [Display(Name="News blackout dates (yyyy-MM-dd)", GroupName="Safety", Order=4)]
        public List<string> NewsBlackout { get; set; }
        [NinjaScriptProperty]
        [Display(Name="Holiday dates (yyyy-MM-dd)", GroupName="Safety", Order=5)]
        public List<string> Holidays { get; set; }
        #endregion
    }
}
