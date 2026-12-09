"""Signals: no look-ahead, known values on hand-built paths, planted effects recovered."""
import numpy as np
import pandas as pd

from desk import config as C
from desk.quant import features as F
from desk.quant.model import QuantEngine
from tests.factories import make_tiny


def test_no_look_ahead_signals_ignore_the_future():
    """Changing every price AFTER date t must not change any signal AT date t."""
    a, b = make_tiny(), make_tiny()
    t = a.close.index[300]
    later = b.prices["date"] > t
    b.prices.loc[later, "close"] *= np.random.default_rng(0).uniform(0.5, 2.0, later.sum())
    b.index.loc[b.index["date"] > t, "close"] *= 1.7
    sig_a, _ = QuantEngine(a).signals_at(t)
    sig_b, _ = QuantEngine(b).signals_at(t)
    pd.testing.assert_frame_equal(sig_a, sig_b)


def test_momentum_and_reversal_match_hand_computation(tiny):
    panels = F.price_panels(tiny)
    rel = np.log(tiny.close["B01"]) - np.log(tiny.index_close.reindex(tiny.close.index))
    i = 350
    assert np.isclose(panels["mom_6m"]["B01"].iloc[i], rel.iloc[i] - rel.iloc[i - C.MOM_LONG_DAYS])
    assert np.isclose(panels["rev_1m"]["B01"].iloc[i], rel.iloc[i] - rel.iloc[i - C.REVERSAL_DAYS])
    hi = tiny.close["B01"].iloc[i - C.HIGH_WINDOW_DAYS + 1: i + 1].max()
    assert np.isclose(panels["near_high"]["B01"].iloc[i], tiny.close["B01"].iloc[i] / hi)


def test_sector_momentum_is_the_sector_average(tiny):
    p = F.price_panels(tiny)
    d = tiny.close.index[300]
    banks = ["B01", "B02", "B03"]
    assert np.isclose(p["sector_mom_1m"].loc[d, "B01"], p["rev_1m"].loc[d, banks].mean())


def test_sue_on_hand_computed_numbers():
    ds = make_tiny()
    eps = [1.0, 1.1, 0.9, 1.2, 1.1, 1.3, 1.0, 1.4, 1.2, 1.6]
    dates = ds.close.index[5::30][: len(eps)]
    ds.earnings = pd.DataFrame({"company_id": "B01", "quarter": range(len(eps)), "announce_date": dates, "eps": eps})
    table = F.sue_table(ds)
    diffs = np.array(eps[4:]) - np.array(eps[:-4])          # seasonal changes
    k = 4
    expected = (diffs[k] - diffs[:k].mean()) / diffs[:k].std(ddof=1)
    assert np.isclose(table["sue"].iloc[0], expected)
    assert table["announce_date"].iloc[0] == dates[k + 4]


def test_sue_weight_fades_and_bumps():
    w = F._sue_weights(200)
    assert w[0] == 1.0 and w[C.SUE_FULL_WEIGHT_DAYS] in (1.0, C.SUE_NEXT_ANNOUNCEMENT_BUMP)
    assert w[C.SUE_FADE_END_DAYS] == 0.0
    assert w[C.QUARTER_DAYS - 5] == C.SUE_NEXT_ANNOUNCEMENT_BUMP       # next announcement inside window


def test_rbi_sensitivity_recovers_a_planted_effect():
    ds = make_tiny()
    close = ds.close.copy()
    for e in ds.macro_events.itertuples():
        if e.rate_change_bps != e.expected_bps:
            i = close.index.searchsorted(e.date)
            close.iloc[i:, :3] *= 0.97                                  # banks fall after hikes
    ds.prices = close.stack().rename("close").reset_index()
    ds._memo.clear()                                                    # prices changed: drop cached views
    sens = F.sector_rbi_sensitivity(ds, before=ds.as_of + pd.Timedelta(days=1))
    assert sens["Banking"] < sens["IT"]


def test_macro_exposure_only_inside_the_horizon(tiny):
    hike_day = tiny.macro_events.loc[tiny.macro_events["rate_change_bps"] == 25, "date"].iloc[-1]
    dates = tiny.close.index
    i = dates.searchsorted(hike_day)
    _, info_in = F.macro_exposure(tiny, dates[i + 2])
    _, info_out = F.macro_exposure(tiny, dates[i + C.HORIZON_DAYS + 1])
    assert info_in is not None and info_in["surprise_bps"] == 25
    assert info_out is None


def test_forward_label_uses_the_future_only_as_a_label(tiny):
    y = F.forward_beat(tiny)
    assert y.iloc[-C.HORIZON_DAYS:].isna().all().all()                 # unknown at T
    assert set(np.unique(y.iloc[:-C.HORIZON_DAYS].to_numpy())) <= {0.0, 1.0}
