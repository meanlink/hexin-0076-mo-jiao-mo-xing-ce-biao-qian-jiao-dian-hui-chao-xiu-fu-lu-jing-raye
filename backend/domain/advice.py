from core.errors import DomainError
from domain import actions,album,cases,chains


def make(conn,key):
    context=cases.find(conn,key,lock=True)
    if context["state"]!="queued":
        raise DomainError(409,"Case no longer awaits route estimation")
    rows=album.reference(conn)
    if sum(row["repetitions"] for row in rows)<30:
        raise DomainError(409,"Insufficient simulated state transitions")
    remaining=context["close_minute"]-context["last_minute"]
    picked=chains.choose(context["current_state"],rows,minutes=remaining)
    if picked is None:
        conn.execute("UPDATE adhesive_cases SET state='overnight' WHERE id=%s",(key,))
        return {
            "case_id":key,"state":"overnight",
            "detail":"No route action can be observed before the closing minute",
            "last_minute":context["last_minute"],"close_minute":context["close_minute"],
        }
    action,normal,score=picked
    number=conn.execute(
        "SELECT coalesce(max(step),0)+1 AS step FROM rework_steps WHERE case_id=%s",(key,),
    ).fetchone()["step"]
    record=conn.execute(
        "INSERT INTO rework_steps(case_id,step,issued_action,recommended_state,success_estimate,issued_minute,earliest_minute) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING *",
        (key,number,action,normal,score,context["last_minute"],context["last_minute"]+actions.MINUTES[action]),
    ).fetchone()
    conn.execute("UPDATE adhesive_cases SET state='routing' WHERE id=%s",(key,))
    return {**record,"history_counts":sum(row["repetitions"] for row in rows)}
