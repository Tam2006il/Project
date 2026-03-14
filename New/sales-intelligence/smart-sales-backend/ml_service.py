"""
ml_service.py
─────────────
Your original ML code from the notebook, converted into a callable function.
Nothing is changed in the ML logic — only wrapped so Flask can call it.
"""

import pandas as pd
import numpy as np
import warnings, calendar
from datetime import datetime, timedelta

warnings.filterwarnings("ignore")

from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler


# ─────────────────────────────────────────────────────────────────────────────
# EXTERNAL CONTEXT LOADER  (from your notebook — unchanged)
# ─────────────────────────────────────────────────────────────────────────────
class ExternalContextLoader:
    TEMP_HIGH_THRESHOLD = 35
    TEMP_LOW_THRESHOLD  = 18

    KNOWN_FESTIVAL_DATES = {
        "01-26", "08-15", "10-02",
        "11-01", "11-02", "11-03",
        "10-24", "10-25",
        "12-25", "01-01",
        "04-14",
        "04-21", "04-22",
        "03-25", "03-26",
    }

    def load(self, context_path):
        if context_path is None:
            return None
        try:
            df = pd.read_excel(context_path)
            df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
            df["date"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
            df = df.dropna(subset=["date"])
            return df
        except FileNotFoundError:
            return None

    def _build_synthetic(self, dates):
        MONTH_WEATHER = {
            1:"sunny", 2:"sunny", 3:"sunny", 4:"sunny",
            5:"sunny", 6:"rainy", 7:"rainy", 8:"rainy",
            9:"cloudy",10:"cloudy",11:"sunny",12:"sunny"
        }
        MONTH_TEMP = {
            1:22, 2:24, 3:28, 4:32,
            5:36, 6:32, 7:29, 8:29,
            9:30, 10:28, 11:25, 12:22
        }
        rows = []
        for d in dates:
            month  = d.month
            md_str = d.strftime("%m-%d")
            rows.append({
                "date"        : d,
                "weather"     : MONTH_WEATHER.get(month, "sunny"),
                "temperature" : MONTH_TEMP.get(month, 28) + np.random.uniform(-2, 2),
                "is_festival" : 1 if md_str in self.KNOWN_FESTIVAL_DATES else 0,
            })
        return pd.DataFrame(rows)

    def engineer(self, context_df, all_dates):
        unique_dates = all_dates.drop_duplicates()
        if context_df is None:
            ctx = self._build_synthetic(unique_dates)
        else:
            missing_dates = unique_dates[~unique_dates.isin(context_df["date"])]
            if len(missing_dates):
                synthetic = self._build_synthetic(missing_dates)
                ctx = pd.concat([context_df, synthetic], ignore_index=True)
            else:
                ctx = context_df.copy()

        ctx = ctx.rename(columns={
            "weather"     : "ctx_weather",
            "temperature" : "ctx_temperature",
            "is_festival" : "ctx_is_festival",
        })

        ctx["ctx_is_rainy_day"]  = (ctx["ctx_weather"] == "rainy").astype(int)
        ctx["ctx_is_sunny_day"]  = (ctx["ctx_weather"] == "sunny").astype(int)
        ctx["ctx_is_stormy_day"] = (ctx["ctx_weather"] == "stormy").astype(int)
        ctx["ctx_high_temp_flag"] = (ctx["ctx_temperature"] > self.TEMP_HIGH_THRESHOLD).astype(int)
        ctx["ctx_low_temp_flag"]  = (ctx["ctx_temperature"] < self.TEMP_LOW_THRESHOLD).astype(int)
        ctx["ctx_is_salary_window"] = (ctx["date"].dt.day <= 5).astype(int)

        if "ctx_is_festival" not in ctx.columns:
            ctx["ctx_is_festival"] = ctx["date"].apply(
                lambda d: 1 if d.strftime("%m-%d") in self.KNOWN_FESTIVAL_DATES else 0)

        return ctx[["date",
                    "ctx_weather", "ctx_temperature", "ctx_is_festival",
                    "ctx_is_rainy_day", "ctx_is_sunny_day", "ctx_is_stormy_day",
                    "ctx_high_temp_flag", "ctx_low_temp_flag",
                    "ctx_is_salary_window"]]


# ─────────────────────────────────────────────────────────────────────────────
# SALES DATA PIPELINE  (from your notebook — unchanged)
# ─────────────────────────────────────────────────────────────────────────────
class SalesDataPipeline:

    PRODUCT_WEATHER = {
        "adidas flip-flop"   : ["rainy", "summer"],
        "crocs clog"         : ["rainy", "summer"],
        "puma slip-on"       : ["rainy", "summer"],
        "bata slip-on"       : ["rainy", "summer"],
        "relaxo sandal"      : ["rainy", "summer"],
        "woodland slip-on"   : ["rainy", "winter"],
        "bata sandal"        : ["summer", "rainy"],
        "puma sandal"        : ["summer"],
        "adidas sandal"      : ["summer"],
        "liberty sandal"     : ["summer"],
        "nike shoes"         : ["winter", "autumn"],
        "bata formal"        : ["winter", "autumn"],
        "nike sneakers"      : ["winter", "autumn"],
        "bata comfort shoe"  : ["all season"],
        "reebok shoes"       : ["winter", "autumn"],
    }

    MONTH_SEASON = {
        1:"winter", 2:"winter", 3:"spring", 4:"spring",
        5:"summer", 6:"rainy",  7:"rainy",  8:"rainy",
        9:"autumn", 10:"autumn",11:"winter",12:"winter"
    }

    def load(self, sales_df, stock_df, product_df, context_path=None):
        """Accept DataFrames directly (already read from multi-sheet Excel)."""
        self.sales_raw   = sales_df
        self.stock_raw   = stock_df
        self.product_raw = product_df
        self._ctx_loader = ExternalContextLoader()
        self._ctx_raw    = self._ctx_loader.load(context_path)
        return self

    def _clean_sales(self):
        df = self.sales_raw.copy()
        df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

        # Flexible column mapping — handles your exact sheet columns
        col_map = {}
        for c in df.columns:
            if "product" in c and "name" in c: col_map[c] = "product_name"
            if "sell" in c or "price" in c:    col_map[c] = "unit_price"
            if "no" in c and "product" in c:   col_map[c] = "quantity_sold"
            if c in ("noofproduct", "no_of_product", "quantity", "qty"): col_map[c] = "quantity_sold"
            if c == "selling": col_map[c] = "unit_price"

        df = df.rename(columns=col_map)

        # Ensure required columns exist
        if "unit_price" not in df.columns and "sales" in df.columns:
            df["unit_price"] = df["sales"]
        if "quantity_sold" not in df.columns:
            df["quantity_sold"] = 1

        df["date"]         = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
        df["product_name"] = df["product_name"].astype(str).str.strip().str.lower()
        df["product_name"] = df["product_name"].str.replace(r"\s+\d+$", "", regex=True)
        df["unit_price"]   = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0)
        df["quantity_sold"]= pd.to_numeric(df["quantity_sold"], errors="coerce").fillna(1)
        df["sales"]        = df["unit_price"] * df["quantity_sold"]
        df = df.dropna(subset=["date", "product_name"])
        return df

    def _clean_stock(self):
        df = self.stock_raw.copy()
        df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

        # Handle your exact column names: Date, salesID, Productname, StockLevel
        col_map = {}
        for c in df.columns:
            if "product" in c and "name" in c: col_map[c] = "product_name"
            if "stock" in c:                   col_map[c] = "stock_remaining"
            if c == "productname":             col_map[c] = "product_name"
            if c == "stocklevel":              col_map[c] = "stock_remaining"

        df = df.rename(columns=col_map)
        df["date"]         = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
        df["product_name"] = df["product_name"].astype(str).str.strip().str.lower()
        df["product_name"] = df["product_name"].str.replace(r"\s+\d+$", "", regex=True)
        df["stock_remaining"] = pd.to_numeric(df["stock_remaining"], errors="coerce").fillna(0)
        df = df.dropna(subset=["date", "product_name"])
        return df

    def _clean_product(self):
        df = self.product_raw.copy()
        df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

        # Handle your exact columns: Product Id, product name, costprice
        col_map = {}
        for c in df.columns:
            if "product" in c and "name" in c: col_map[c] = "product_name"
            if "cost" in c:                    col_map[c] = "cost_price"
            if c == "productname":             col_map[c] = "product_name"
            if c == "costprice":               col_map[c] = "cost_price"

        df = df.rename(columns=col_map)
        df["product_name"] = df["product_name"].astype(str).str.strip().str.lower()
        df["cost_price"]   = pd.to_numeric(df["cost_price"], errors="coerce").fillna(0)
        df = df.dropna(subset=["product_name"])
        df = df.drop_duplicates(subset=["product_name"])
        return df[["product_name", "cost_price"]]

    def build(self):
        sales   = self._clean_sales()
        stock   = self._clean_stock()
        product = self._clean_product()

        daily = sales.groupby(["date", "product_name"], as_index=False).agg(
            quantity_sold=("quantity_sold", "sum"),
            sales=("sales", "sum"),
            unit_price=("unit_price", "mean")
        )

        latest_stock = (stock.sort_values("date")
                             .groupby("product_name", as_index=False)
                             .last()[["product_name", "stock_remaining"]])

        df = daily.merge(latest_stock, on="product_name", how="left")
        df = df.merge(product, on="product_name", how="left")
        df["stock_remaining"] = df["stock_remaining"].fillna(0)
        df["cost_price"]      = df["cost_price"].fillna(df["unit_price"] * 0.65)

        df = df.sort_values(["product_name", "date"]).reset_index(drop=True)
        df["day_of_week"]    = df["date"].dt.dayofweek
        df["is_weekend"]     = (df["day_of_week"] >= 5).astype(int)
        df["month"]          = df["date"].dt.month
        df["is_month_start"] = df["date"].dt.is_month_start.astype(int)
        df["is_month_end"]   = df["date"].dt.is_month_end.astype(int)
        df["season"]         = df["month"].map(self.MONTH_SEASON)

        def season_match(row):
            tags = self.PRODUCT_WEATHER.get(row["product_name"], ["all season"])
            return 1 if (row["season"] in tags or "all season" in tags) else 0
        df["season_match"] = df.apply(season_match, axis=1)

        df["lag_1"]  = df.groupby("product_name")["sales"].shift(1)
        df["lag_7"]  = df.groupby("product_name")["sales"].shift(7)
        df["avg_3d"] = df.groupby("product_name")["sales"].transform(
            lambda x: x.rolling(3, min_periods=1).mean())
        df["avg_7d"] = df.groupby("product_name")["sales"].transform(
            lambda x: x.rolling(7, min_periods=1).mean())
        df["growth"] = ((df["sales"] - df["lag_1"]) / df["lag_1"].replace(0, np.nan))
        df["profit_per_unit"] = df["unit_price"] - df["cost_price"]
        df["profit"]          = df["profit_per_unit"] * df["quantity_sold"]

        ctx_df = self._ctx_loader.engineer(self._ctx_raw, df["date"])
        df = df.merge(ctx_df, on="date", how="left")

        ctx_num_cols = ["ctx_temperature", "ctx_is_festival",
                        "ctx_is_rainy_day", "ctx_is_sunny_day",
                        "ctx_is_stormy_day", "ctx_high_temp_flag",
                        "ctx_low_temp_flag", "ctx_is_salary_window"]
        for col in ctx_num_cols:
            df[col] = df[col].fillna(0)
        df["ctx_weather"] = df["ctx_weather"].fillna("sunny")

        df["ctx_rain_season_boost"] = (df["ctx_is_rainy_day"] * df["season_match"]).astype(int)
        df["ctx_festival_weekend"]  = (df["ctx_is_festival"] * df["is_weekend"]).astype(int)

        self.df = df
        return df


# ─────────────────────────────────────────────────────────────────────────────
# MODULE 1 — SALES FACTOR ANALYSIS  (from your notebook — unchanged)
# ─────────────────────────────────────────────────────────────────────────────
class SalesFactorAnalysis:

    FEATURES = [
        "is_weekend", "is_month_start", "is_month_end",
        "day_of_week", "month", "season_match",
        "avg_3d", "avg_7d", "lag_1", "lag_7",
        "ctx_is_rainy_day", "ctx_is_sunny_day", "ctx_is_stormy_day",
        "ctx_high_temp_flag", "ctx_low_temp_flag", "ctx_is_festival",
        "ctx_is_salary_window", "ctx_rain_season_boost", "ctx_festival_weekend",
    ]

    SEASON_REASON = {
        "rainy"  : "It's rainy season — waterproof & slip-on footwear demand is HIGH",
        "summer" : "It's summer — sandals and open footwear are selling fast",
        "winter" : "It's winter — closed shoes and formal footwear demand is HIGH",
        "autumn" : "It's autumn — moderate demand across all categories",
        "spring" : "It's spring — light footwear demand is picking up",
    }

    def __init__(self):
        self.model    = RandomForestRegressor(n_estimators=150, random_state=42)
        self.trained_ = False
        self.imp_     = {}

    def fit(self, df):
        data = df[self.FEATURES + ["sales"]].dropna()
        if len(data) < 10:
            return self
        X, y = data[self.FEATURES].values, data["sales"].values
        self.model.fit(X, y)
        self.imp_     = dict(zip(self.FEATURES, self.model.feature_importances_))
        self.trained_ = True
        return self

    def get_today_analysis(self, df):
        """Return dict of today's sales analysis results."""
        today      = df["date"].max()
        today_data = df[df["date"] == today]
        if today_data.empty:
            return {}

        season      = today_data["season"].iloc[0]
        total_sales = float(today_data["sales"].sum())
        total_units = int(today_data["quantity_sold"].sum())
        avg_daily   = float(df.groupby("date")["sales"].sum().mean())
        delta_pct   = (total_sales - avg_daily) / avg_daily * 100 if avg_daily else 0
        direction   = "HIGH" if delta_pct >= 0 else "LOW"

        top_products = (today_data.sort_values("sales", ascending=False)
                        .head(3)["product_name"]
                        .tolist())

        row = today_data.iloc[0]
        weather     = str(row.get("ctx_weather", "sunny")).capitalize()
        temperature = float(row.get("ctx_temperature", 28))
        is_festival = bool(row.get("ctx_is_festival", 0) == 1)

        top_features = []
        if self.trained_:
            top_features = sorted(self.imp_.items(), key=lambda x: -x[1])[:3]
            top_features = [(f, round(v * 100, 1)) for f, v in top_features]

        return {
            "date"         : str(today.date()),
            "day_name"     : calendar.day_name[today.dayofweek],
            "season"       : season.capitalize(),
            "weather"      : weather,
            "temperature"  : round(temperature, 1),
            "is_festival"  : is_festival,
            "total_sales"  : round(total_sales, 2),
            "total_units"  : total_units,
            "avg_daily"    : round(avg_daily, 2),
            "delta_pct"    : round(delta_pct, 1),
            "direction"    : direction,
            "top_products" : [p.title() for p in top_products],
            "top_features" : top_features,
            "season_reason": self.SEASON_REASON.get(season, ""),
        }


# ─────────────────────────────────────────────────────────────────────────────
# MODULE 2 — PRODUCT TREND ANALYSIS  (from your notebook — unchanged)
# ─────────────────────────────────────────────────────────────────────────────
class ProductTrendAnalysis:

    def __init__(self):
        self.results_ = {}

    def _slope(self, values):
        x = np.arange(len(values)).reshape(-1, 1)
        y = np.array(values)
        mask = ~np.isnan(y)
        if mask.sum() < 3:
            return 0.0
        from sklearn.linear_model import LinearRegression
        reg = LinearRegression().fit(x[mask], y[mask])
        return float(reg.coef_[0])

    def fit(self, df):
        for product, pdata in df.groupby("product_name"):
            pdata      = pdata.sort_values("date")
            qty_series = pdata["quantity_sold"].values
            sal_series = pdata["sales"].values

            slope     = self._slope(qty_series)
            avg_qty   = float(np.mean(qty_series))
            total_sal = float(np.sum(sal_series))
            freq      = len(pdata)

            direction = ("Rising"  if slope >  0.3 else
                         "Falling" if slope < -0.3 else
                         "Stable")

            peak_day_idx = (pdata.groupby("day_of_week")["quantity_sold"]
                            .mean().idxmax())
            peak_day = calendar.day_name[peak_day_idx]

            avg_festival = float(pdata["ctx_is_festival"].mean()) if "ctx_is_festival" in pdata else 0
            avg_rainy    = float(pdata["ctx_is_rainy_day"].mean()) if "ctx_is_rainy_day" in pdata else 0

            self.results_[product] = {
                "product"          : product.title(),
                "slope"            : round(slope, 3),
                "direction"        : direction,
                "avg_qty"          : round(avg_qty, 1),
                "total_sales"      : round(total_sal, 0),
                "freq"             : freq,
                "peak_day"         : peak_day,
                "avg_festival_pct" : round(avg_festival * 100, 1),
                "avg_rainy_pct"    : round(avg_rainy * 100, 1),
            }
        return self

    def get_trending(self, top_n=5):
        df = pd.DataFrame(self.results_.values())
        if df.empty:
            return []
        df["score"] = df["slope"] * 3 + df["freq"] + df["total_sales"] / 5000
        top = df.sort_values("score", ascending=False).head(top_n)
        return top.to_dict("records")

    def get_all_trends(self):
        df = pd.DataFrame(self.results_.values())
        if df.empty:
            return []
        return df.sort_values("slope", ascending=False).to_dict("records")


# ─────────────────────────────────────────────────────────────────────────────
# MODULE 3 — STOCK RECOMMENDATION  (from your notebook — unchanged)
# ─────────────────────────────────────────────────────────────────────────────
class StockRecommendationEngine:

    def __init__(self, lead_time=3, z=1.65, forecast_days=7):
        self.lead_time     = lead_time
        self.z             = z
        self.forecast_days = forecast_days
        self.recs_         = {}

    def fit(self, df, pipeline):
        season    = pipeline.MONTH_SEASON.get(datetime.today().month, "autumn")
        today     = df["date"].max()
        today_ctx = df[df["date"] == today].iloc[0] if len(df[df["date"] == today]) else {}

        is_festival = today_ctx.get("ctx_is_festival", 0) if hasattr(today_ctx, "get") else 0
        is_rainy    = today_ctx.get("ctx_is_rainy_day", 0) if hasattr(today_ctx, "get") else 0

        for product, pdata in df.groupby("product_name"):
            pdata  = pdata.sort_values("date")
            qty    = pdata["quantity_sold"].values
            avg_q  = float(np.mean(qty))
            std_q  = float(np.std(qty)) if len(qty) > 1 else avg_q * 0.2
            stock  = float(pdata["stock_remaining"].iloc[-1])

            safety_stock  = self.z * std_q * np.sqrt(self.lead_time)
            order_qty     = avg_q * self.forecast_days + safety_stock
            days_left     = stock / avg_q if avg_q > 0 else 999

            tags       = pipeline.PRODUCT_WEATHER.get(product, ["all season"])
            in_season  = season in tags or "all season" in tags
            season_boost   = 1.3 if in_season else 0.8
            festival_boost = 1.25 if is_festival else 1.0
            rain_boost     = 1.20 if (is_rainy and "rainy" in tags) else 1.0
            adjusted_order = round(order_qty * season_boost * festival_boost * rain_boost)

            risk = ("CRITICAL" if days_left < self.lead_time else
                    "WARNING"  if days_left < self.lead_time * 2 else
                    "SAFE")

            if in_season:
                reason = (f"It is {season} season — {product.title()} is IN DEMAND. "
                          f"Order {adjusted_order} units to cover {self.forecast_days} days.")
            else:
                reason = (f"{product.title()} is off-season right now ({season}). "
                          f"Maintain minimal stock of {adjusted_order} units.")

            if days_left < self.lead_time:
                reason = f"URGENT — only {days_left:.1f} days of stock left! " + reason

            self.recs_[product] = {
                "product"       : product.title(),
                "current_stock" : round(stock),
                "avg_daily_qty" : round(avg_q, 1),
                "order_qty"     : adjusted_order,
                "days_left"     : round(days_left, 1),
                "risk"          : risk,
                "in_season"     : in_season,
                "season"        : season,
                "reason"        : reason,
            }
        return self

    def get_recommendations(self):
        return sorted(self.recs_.values(), key=lambda x: x["days_left"])


# ─────────────────────────────────────────────────────────────────────────────
# SALES FORECASTER  (from your notebook — unchanged)
# ─────────────────────────────────────────────────────────────────────────────
class SalesForecaster:

    FEATURES = [
        "is_weekend", "month", "day_of_week", "season_match",
        "avg_3d", "avg_7d", "lag_1", "is_month_start", "is_month_end",
        "ctx_is_rainy_day", "ctx_is_sunny_day", "ctx_is_stormy_day",
        "ctx_high_temp_flag", "ctx_low_temp_flag", "ctx_is_festival",
        "ctx_is_salary_window", "ctx_rain_season_boost", "ctx_festival_weekend",
    ]

    def __init__(self):
        self.model   = GradientBoostingRegressor(
            n_estimators=200, max_depth=3, learning_rate=0.05, random_state=42)
        self.scaler  = StandardScaler()
        self.trained = False

    def fit(self, df):
        agg_dict = {
            "total_sales"            : ("sales",                "sum"),
            "is_weekend"             : ("is_weekend",           "max"),
            "month"                  : ("month",                "max"),
            "day_of_week"            : ("day_of_week",          "max"),
            "season_match"           : ("season_match",         "mean"),
            "avg_3d"                 : ("avg_3d",               "mean"),
            "avg_7d"                 : ("avg_7d",               "mean"),
            "lag_1"                  : ("lag_1",                "mean"),
            "is_month_start"         : ("is_month_start",       "max"),
            "is_month_end"           : ("is_month_end",         "max"),
            "ctx_is_rainy_day"       : ("ctx_is_rainy_day",     "max"),
            "ctx_is_sunny_day"       : ("ctx_is_sunny_day",     "max"),
            "ctx_is_stormy_day"      : ("ctx_is_stormy_day",    "max"),
            "ctx_high_temp_flag"     : ("ctx_high_temp_flag",   "max"),
            "ctx_low_temp_flag"      : ("ctx_low_temp_flag",    "max"),
            "ctx_is_festival"        : ("ctx_is_festival",      "max"),
            "ctx_is_salary_window"   : ("ctx_is_salary_window", "max"),
            "ctx_rain_season_boost"  : ("ctx_rain_season_boost","max"),
            "ctx_festival_weekend"   : ("ctx_festival_weekend", "max"),
        }
        daily = df.groupby("date").agg(**agg_dict).reset_index().dropna()

        if len(daily) < 5:
            self.fallback_avg = df.groupby("date")["sales"].sum().mean()
            return self

        X  = daily[self.FEATURES].values
        y  = daily["total_sales"].values
        Xs = self.scaler.fit_transform(X)
        self.model.fit(Xs, y)
        self.trained = True
        self.daily_  = daily
        return self

    def get_tomorrow_forecast(self, df, pipeline):
        """Return dict with tomorrow's forecast details."""
        today    = df["date"].max()
        tomorrow = today + timedelta(days=1)
        dow      = tomorrow.weekday()
        month    = tomorrow.month
        season   = pipeline.MONTH_SEASON.get(month, "autumn")

        avg_season_match = df[df["season"] == season]["season_match"].mean()
        avg_3d = df[df["date"] >= today - timedelta(days=3)]["sales"].sum() / 3
        avg_7d = df[df["date"] >= today - timedelta(days=7)]["sales"].sum() / 7
        lag_1  = df[df["date"] == today]["sales"].sum()

        today_ctx = df[df["date"] == today].iloc[0] if len(df[df["date"] == today]) else {}
        def _ctx(key, default=0):
            return today_ctx.get(key, default) if hasattr(today_ctx, "get") else default

        row = pd.DataFrame([{
            "is_weekend"           : 1 if dow >= 5 else 0,
            "month"                : month,
            "day_of_week"          : dow,
            "season_match"         : avg_season_match if not np.isnan(avg_season_match) else 0.6,
            "avg_3d"               : avg_3d,
            "avg_7d"               : avg_7d,
            "lag_1"                : lag_1,
            "is_month_start"       : 1 if tomorrow.day == 1 else 0,
            "is_month_end"         : 1 if tomorrow.day == calendar.monthrange(tomorrow.year, month)[1] else 0,
            "ctx_is_rainy_day"     : _ctx("ctx_is_rainy_day"),
            "ctx_is_sunny_day"     : _ctx("ctx_is_sunny_day"),
            "ctx_is_stormy_day"    : _ctx("ctx_is_stormy_day"),
            "ctx_high_temp_flag"   : _ctx("ctx_high_temp_flag"),
            "ctx_low_temp_flag"    : _ctx("ctx_low_temp_flag"),
            "ctx_is_festival"      : _ctx("ctx_is_festival"),
            "ctx_is_salary_window" : 1 if tomorrow.day <= 5 else 0,
            "ctx_rain_season_boost": _ctx("ctx_is_rainy_day") * int(not np.isnan(avg_season_match)),
            "ctx_festival_weekend" : _ctx("ctx_is_festival") * (1 if dow >= 5 else 0),
        }])

        if self.trained:
            X_sc = self.scaler.transform(row[self.FEATURES].values)
            pred = float(self.model.predict(X_sc)[0])
        else:
            pred = float(getattr(self, "fallback_avg", lag_1))

        recent_std = df.groupby("date")["sales"].sum().std()
        lower = max(0, pred - recent_std * 0.5)
        upper = pred + recent_std * 0.5
        change_pct = (pred - lag_1) / lag_1 * 100 if lag_1 else 0

        SEASON_REASON = {
            "rainy"  : "Waterproof & slip-on footwear demand is HIGH",
            "summer" : "Sandals and open footwear are selling fast",
            "winter" : "Closed shoes and formal footwear demand is HIGH",
            "autumn" : "Moderate demand across all categories",
            "spring" : "Light footwear demand is picking up",
        }

        return {
            "forecast_date" : str(tomorrow.date()),
            "day_name"      : calendar.day_name[dow],
            "predicted_sales": round(pred, 2),
            "lower_band"    : round(lower, 2),
            "upper_band"    : round(upper, 2),
            "today_actual"  : round(float(lag_1), 2),
            "change_pct"    : round(change_pct, 1),
            "season"        : season.capitalize(),
            "season_note"   : SEASON_REASON.get(season, ""),
            "is_weekend"    : dow >= 5,
        }


# ─────────────────────────────────────────────────────────────────────────────
# MASTER RUN FUNCTION — called by Flask
# ─────────────────────────────────────────────────────────────────────────────
def run_ml_prediction(sales_df, stock_df, product_df):
    """
    Main entry point called by Flask.
    Accepts three DataFrames (from your 3-sheet Excel).
    Returns a structured dict with all prediction results.
    """
    pipeline   = SalesDataPipeline()
    pipeline.load(sales_df, stock_df, product_df, context_path=None)
    df = pipeline.build()

    factor    = SalesFactorAnalysis()
    trend     = ProductTrendAnalysis()
    stock_eng = StockRecommendationEngine(lead_time=3, z=1.65, forecast_days=7)
    forecaster= SalesForecaster()

    factor.fit(df)
    trend.fit(df)
    stock_eng.fit(df, pipeline)
    forecaster.fit(df)

    results = {
        "today_analysis"  : factor.get_today_analysis(df),
        "tomorrow_forecast": forecaster.get_tomorrow_forecast(df, pipeline),
        "trending_products": trend.get_trending(top_n=5),
        "all_trends"      : trend.get_all_trends(),
        "stock_recommendations": stock_eng.get_recommendations(),
    }

    return results
