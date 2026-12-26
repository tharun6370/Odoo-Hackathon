from src.leadpilot import LeadPilotStore


def test_lead_quotation_and_summary():
    store = LeadPilotStore(":memory:")
    try:
        lead_id = store.add_lead(
            name="Arjun Kumar",
            company="Bright Retail",
            email="arjun@example.com",
            stage="qualified",
            estimated_value=50000.0,
            follow_up_date="2027-01-05",
        )
        assert lead_id > 0
        assert len(store.list_leads(stage="qualified")) == 1

        quote = store.create_quotation(
            lead_id=lead_id,
            title="Annual Workspace Plan",
            items=[
                {"description": "Setup", "qty": 1, "unit_price": 15000},
                {"description": "Seats", "qty": 5, "unit_price": 2000},
            ],
        )
        assert quote["total_amount"] == 25000.0

        summary = store.pipeline_summary()
        assert summary["total_leads"] == 1
        assert summary["pipeline_value"] == 50000.0
        assert summary["quoted_total"] == 25000.0
    finally:
        store.close()
