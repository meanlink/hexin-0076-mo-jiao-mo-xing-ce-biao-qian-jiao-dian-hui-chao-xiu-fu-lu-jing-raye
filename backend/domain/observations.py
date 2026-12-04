from psycopg.types.json import Jsonb

from core.errors import DomainError
from core.jobs import enqueue
from domain.cases import find


def current_step(conn,key):
    return conn.execute(
        "SELECT * FROM rework_steps WHERE case_id=%s ORDER BY step DESC LIMIT 1",(key,),
    ).fetchone()


def reroute_job(conn,key,number):
    return conn.execute(
        "SELECT id,kind,status FROM jobs WHERE kind='route-residue' AND payload @> %s ORDER BY id DESC LIMIT 1",
        (Jsonb({"case_id":key,"step":number}),),
    ).fetchone()


def observe(conn,key,body,actor):
    context=find(conn,key,lock=True)
    if context["operator_id"]!=actor:
        raise DomainError(409,"Only the operator may observe an issued route step")
    advice=current_step(conn,key)
    prior=conn.execute(
        "SELECT * FROM rework_steps WHERE case_id=%s AND observed_state=%s AND observed_minute=%s "
        "ORDER BY step DESC LIMIT 1",
        (key,body.state,body.minute),
    ).fetchone()
    if prior is not None:
        return {"step":prior,"job":reroute_job(conn,key,prior["step"]),"state":context["state"],"replayed":True}
    if context["state"]!="routing" or advice is None or advice["observed_state"] is not None:
        raise DomainError(409,"No issued route step awaits an observation")
    if body.minute<advice["earliest_minute"]:
        raise DomainError(409,"Label reclip interval for this route action is still open")
    saved=conn.execute(
        "UPDATE rework_steps SET observed_state=%s,observed_minute=%s WHERE case_id=%s AND step=%s RETURNING *",
        (body.state,body.minute,key,advice["step"]),
    ).fetchone()
    if body.state=="dry":
        next_state="ready" if body.minute<=context["close_minute"] else "overnight"
        job=None
    elif advice["step"]>=12:
        next_state,job="observing",None
    else:
        job=enqueue(conn,"route-residue",{"case_id":key,"step":advice["step"]})
        next_state="queued"
    conn.execute(
        "UPDATE adhesive_cases SET last_minute=%s,current_state=%s,state=%s WHERE id=%s",
        (body.minute,body.state,next_state,key),
    )
    return {"step":saved,"job":job,"state":next_state,"replayed":False}
