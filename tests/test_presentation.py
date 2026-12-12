import pandas as pd

from marketing_agent.presentation import format_frame, format_value

def test_metric_number_currency_and_crm_missing_formatting():
    assert format_value(585.0,"clicks")=="585"
    assert format_value(16_400.0,"spend")=="₹16,400"
    assert format_value(1234.567,"cpvl")=="₹1,234.57"
    assert format_value(None,"valid_leads",crm_missing=True)=="N/A – upload CRM file"
    assert format_value(float("nan"),"clicks")=="N/A"

def test_table_formatting_uses_display_copy_and_preserves_source():
    source=pd.DataFrame({"date":[pd.Timestamp("2026-11-21")],"clicks":[585.0],"spend":[float("nan")],"phone":[9876500001]})
    display=format_frame(source)
    assert display.iloc[0].to_dict()=={"date":"21 Nov 2026","clicks":"585","spend":"—","phone":"9876500001"}
    assert pd.isna(source.loc[0,"spend"])
    assert source.loc[0,"clicks"]==585.0
