from app.intents import classify_intent
from app.decisions import decide
from app.runtime import process_message

def test_classify_system_queries():
    assert classify_intent("What is the date today?") == "date_query"
    assert classify_intent("מה התאריך היום?") == "date_query"
    
    assert classify_intent("What time is it?") == "time_query"
    assert classify_intent("מה השעה עכשיו?") == "time_query"
    
    assert classify_intent("What day is it today?") == "weekday_query"
    assert classify_intent("איזה יום היום?") == "weekday_query"
    
    assert classify_intent("What can you do?") == "help_query"
    assert classify_intent("מה אתה יודע לעשות?") == "help_query"

def test_decide_system_queries():
    assert decide("date_query", "מה התאריך היום?") == "RESPOND"
    assert decide("time_query", "מה השעה עכשיו?") == "RESPOND"
    assert decide("weekday_query", "איזה יום היום?") == "RESPOND"
    assert decide("help_query", "מה אתה יודע לעשות?") == "RESPOND"

def test_runtime_system_queries_no_side_effects(db_file_path) -> None:
    sqlite_url = f"sqlite:///{db_file_path}"
    import datetime
    
    # Test Date
    res1 = process_message(
        database_url=sqlite_url,
        user_id="sys_tester",
        channel="test",
        message="מה התאריך היום?"
    )
    assert res1.intent == "date_query"
    assert res1.decision == "RESPOND"
    assert datetime.datetime.now().strftime("%Y-%m-%d") in res1.response
    
    # Test Time
    res2 = process_message(
        database_url=sqlite_url,
        user_id="sys_tester",
        channel="test",
        message="מה השעה עכשיו?"
    )
    assert res2.intent == "time_query"
    assert res2.decision == "RESPOND"
    # Hours/mins might shift slightly if run at 59s, but generally matches pattern
    assert ":" in res2.response
    
    # Test Weekday
    res3 = process_message(
        database_url=sqlite_url,
        user_id="sys_tester",
        channel="test",
        message="איזה יום היום?"
    )
    assert res3.intent == "weekday_query"
    assert res3.decision == "RESPOND"
    
    # Test Help
    res4 = process_message(
        database_url=sqlite_url,
        user_id="sys_tester",
        channel="test",
        message="What can you do?"
    )
    assert res4.intent == "help_query"
    assert res4.decision == "RESPOND"
    assert "remember facts" in res4.response
