def grade_easy(state):
    return 1.0 if state["service_status"] == "healthy" else 0.0

def grade_medium(state):
    return 1.0 if state["cpu"] < 70 else 0.0

def grade_hard(state):
    if state["service_status"] == "healthy" and state["cpu"] < 70:
        return 1.0
    return 0.0