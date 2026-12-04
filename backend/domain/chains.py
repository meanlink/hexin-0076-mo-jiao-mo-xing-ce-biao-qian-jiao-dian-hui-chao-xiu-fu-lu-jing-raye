from functools import lru_cache

from domain.actions import MINUTES,STATES,permitted


def transitions(history):
    counts={}
    for item in history:
        key=(item["state_before"],item["action"],item["state_after"])
        counts[key]=item["repetitions"]
    return {
        (state,action):probability(state,action,counts)
        for state in STATES for action in permitted(state)
    }


def probability(state,action,counts):
    smoothed={end:counts.get((state,action,end),0)+1 for end in STATES}
    total=sum(smoothed.values())
    return {end:amount/total for end,amount in smoothed.items()}


def choose(state,rows,turns=2,minutes=0):
    """Pick the action with the best chance of an observed dry state.

    Only actions whose waiting window closes within ``minutes`` can still be
    verified before the shift ends; anything slower is left overnight.
    """
    chain=transitions(rows)

    @lru_cache(maxsize=None)
    def chance(condition,remaining,left):
        if condition=="dry":
            return 1.0
        if remaining==0:
            return 0.0
        return max(
            (expected(condition,a,remaining,left) for a in permitted(condition) if MINUTES[a]<=left),
            default=0.0,
        )

    def expected(condition,action,remaining,left):
        return sum(
            p*chance(next_state,remaining-1,left-MINUTES[action])
            for next_state,p in chain[(condition,action)].items()
        )

    feasible=[a for a in permitted(state) if MINUTES[a]<=minutes]
    if not feasible:
        return None
    action=max(feasible,key=lambda candidate:(expected(state,candidate,turns,minutes),-MINUTES[candidate]))
    probabilities=chain[(state,action)]
    return action,max(probabilities,key=probabilities.get),round(expected(state,action,turns,minutes),6)
