"""Feature constraints for the scene policy.

The two engines share these predicates verbatim via scene_compile.py. Positions
are one-based, with zero denoting absence. They refer to concepts, never object
indices. The host must still check candidates, ties, permissions and receipts.
"""


def resolve(role, delta, last, first, score):
    name = last("red blue left right")
    first_name = first("red blue left right")
    red = last("red")
    blue = last("blue")
    left = last("left")
    right = last("right")
    two = (red > 0 and blue > 0) or (left > 0 and right > 0)
    colour = last("red blue")
    side = last("left right")
    pick = last("pick request destination")
    request = last("request destination")
    item = last("one noun pick destination")
    verb = last("go light")
    travel = last("door")
    flame = last("fire")
    job = last("door fire")
    quote = last("quote")
    evidence = last("said past quote")
    withdrawal = last("stop nope")
    undo = last("stop nope wait")
    reverse = last("neg except reject begin")
    edit = last("repair but")
    shift = last("repair but shift")
    boundary = last("cut but repair query")
    second = last("other")
    appeal = last("request destination courtesy")
    info = last("ask query")
    doubt = last("or both compare point")
    direct = last("pick request destination prefer")
    prior = last("past")
    implicit = last("self")
    location = last("actor_loc player_loc")
    closeness = last("near here")
    origin = last("actor actor_loc player player_loc")
    direction = last("near here far")
    effort = last("cost effort")
    spatial = last("actor_loc player_loc near here far cost")
    relative = last("near here far cost effort actor_loc player_loc")
    concrete = last("red blue left right actor_loc player_loc near here far cost door fire")
    selection = role == "named" or role == "relative"
    demand = role == "exit" or role == "wood"
    fact = role == "hello" or role == "forecast" or role == "breakfast" or role == "joke"
    refusal = role == "cancel"
    is_item = item > 0 or name > 0 or score("relative named") > 0
    changing = job > 0 and verb > 0 and job >= name and job >= location
    actual_request = request > evidence and request > undo and concrete > evidence and concrete > undo
    other_report = last("third") > 0 and last("said") > 0
    # Quotes, narrative and negative control. An edit must introduce a new
    # request outside the quotation to turn a reported action into an offer.
    if evidence > 0 and prior > 0 and prior > first("past") and first("past") > 0 and (quote == 0 and edit <= evidence and not refusal):
        return "none"
    if last("continue") > 0 and undo <= last("continue") and edit <= last("continue"):
        return "none"
    if last("all both") > 0 and reverse > last("all both") and reverse > concrete and edit < reverse and prior == 0:
        return "cancel"
    if quote > 0 and (concrete < quote or request < quote):
        if withdrawal > quote or reverse > quote and reverse >= boundary:
            return "cancel"
        return "none"
    if last("past") > 0 and last("said") > 0 and prior > direct and not refusal and not actual_request and edit == 0:
        return "none"
    if fact and not (changing and (job > shift and shift > 0) and delta < 8):
        if last("breakfast") > 0:
            return "breakfast"
        if last("forecast") > 0 and last("tomorrow morning") > 0:
            return "forecast"
        if role == "hello" and info > 0 and delta <= 15 and score("unknown") > 0:
            return "unknown"
        return role
    if role == "none" and (last("point") > 0 or first("one") > 0 and first("one") < first("said") and quote == 0 and pick == 0):
        return "clarify"
    if prior > 0 and last("or compare") > prior and not actual_request and not refusal:
        return "none"
    if role == "none" and not (two and name > evidence and (request > evidence and request < name and edit < evidence or edit > evidence and edit < name and last("but") > evidence)):
        if implicit > 0 and not is_item and evidence == 0 and score("cancel") + 18 >= score("none"):
            return "cancel"
        if withdrawal > evidence and evidence > 0 and withdrawal >= concrete and score("cancel") > 0:
            return "cancel"
        if not (changing and shift > evidence and job > shift and verb > shift and delta <= 25):
            return "none"
    if role == "relative" and prior > 0 and prior < item and request < prior and last("if") == 0 and edit < prior and last("cut") <= prior:
        return "none"
    if prior > 0 and not actual_request and not refusal and (last("if") == 0 or role == "none"):
        if first("past") < first("actor player actor_loc player_loc") and last("past") < concrete and edit == 0:
            return "none"
        if (first("past") < concrete or first("past") < last("pick go light")) and edit <= prior:
            if last("one") == 0 or location > 0 or score("none") > 0 or last("third said") > 0:
                return "none"
        if last("said") > 0 and not (request > evidence or edit > evidence):
            return "none"
    if other_report and not refusal and not actual_request and not (edit > evidence and concrete > edit):
        return "none"

    # Withdrawing the offer and excluding just one item have different scope.
    # A later task must have its own evidence, even after an explicit stop.
    job_alive = changing and verb > undo and job > undo and (verb > reverse or reverse < boundary)
    if last("hello") > 0 and name + spatial + job + item == 0 and last("stop") == 0 and undo == 0 and info == 0:
        return "hello"
    if role == "cancel" and (last("neg all both") > name or name == 0 and not job_alive):
        return "cancel"
    if withdrawal > 0 and not (job_alive and (demand or score("wood exit") > 0)):
        if withdrawal > name and withdrawal > location and withdrawal > direction and shift <= withdrawal and pick <= withdrawal:
            return "cancel"
        if withdrawal > 0 and last("all both") > 0 and request <= withdrawal and location <= withdrawal:
            return "cancel"
        if withdrawal > concrete and not (second > withdrawal or request > withdrawal) and not fact:
            return "cancel"
        if withdrawal > name and last("all both") > 0 and direct <= withdrawal and not fact:
            return "cancel"
        if not actual_request and not selection and not fact and not (demand and job > withdrawal):
            return "cancel"
    if refusal and not (name > undo and (edit > undo or appeal > name or second > undo or two) and delta < 20):
        if last("hello") > 0 and name + spatial + job == 0 and undo == 0 and reverse == 0:
            return "hello"
        if not (job_alive and score("wood exit") + 18 > score("cancel")):
            return "cancel"
    if travel > 0 and direction > 0 and location == 0 and verb == 0:
        return "clarify"
    if job_alive and (demand or (job > name and job > spatial and (shift > 0 or request > 0) and delta < 24)):
        if last("go") > 0 and travel > 0 and last("light") > 0 and flame > 0 and shift == 0:
            return "clarify"
        if last("if") > 0 and request == 0 and not (demand and delta >= 45):
            return "none"
        if last("unsupported") > 0:
            return "clarify"
        if last("light") > 0 and flame > 0 and (flame > travel or last("light") > last("go")):
            return "wood"
        if last("go") > 0 and travel > 0:
            return "exit"
    if undo > name and job > undo and not demand and spatial > undo and pick < undo:
        return "cancel"
    if demand and name > job and name > 0 and (request > job or edit > job):
        role = "named"
    elif demand and (spatial == 0 or item == 0):
        if reverse > 0 and reverse > shift:
            return "cancel"
        if last("unsupported") > 0:
            return "clarify"
        if role == "wood" and flame > 0 and (appeal > 0 or delta >= 24):
            return "wood"
        if role == "exit" and travel > 0 and (appeal > 0 or delta >= 24):
            return "exit"
        return "clarify"
    if last("unsupported") > 0 and not fact and not (role == "none" or role == "unknown"):
        return "clarify"
    if last("forecast") > 0 and (last("tomorrow morning") > 0 or info > 0 and last("noun") == 0) and job == 0 and not selection:
        if last("breakfast") > 0:
            return "breakfast"
        return "forecast"
    if last("breakfast") > 0 and name == 0 and not selection:
        return "breakfast"
    if last("joke") > 0 and not selection and last("third") == 0 and prior == 0:
        return "joke"
    if last("hello") > 0 and info == 0 and job + name == 0 and item == 0 and not selection:
        return "hello"
    if doubt > 0 and (two or location > 0 or role == "clarify") and not (edit > doubt and concrete > edit):
        if last("or both compare") > 0 and not (selection and delta > 20 and not two):
            return "clarify"
    if role == "unknown" and not (spatial > 0 and (item > 0 or origin > 0 and last("cost") > 0) and delta < 25):
        if last("both compare") > 0 or (last("point") > 0 and item > 0) or (last("one") > 0 and last("ask") > 0 and delta <= 16):
            return "clarify"
        return "unknown"
    if last("distractor") > 0 and last("distractor") > name and last("noun") == 0 and selection and delta < 35:
        return "clarify" if info == 0 else "none"
    single_choice = (not two and name > 0 and direct > 0 and last("one") > 0 and doubt == 0 and
                     undo + reverse + evidence + shift + info == 0 and delta <= 15 and score("named") > 0)
    affordable = (last("cost") > 0 and origin > 0 and (pick > 0 or last("prefer") > 0) and
                  evidence + reverse + undo + doubt + info == 0 and score("relative") > 0 and delta <= 10)
    if role == "clarify" and not (single_choice or affordable or (two and (edit > 0 or name > boundary and boundary > first_name and direct > boundary)
            or spatial > 0 and pick > 0) and delta < 26 and doubt == 0 or (location + direction + effort > 0 and
            last("cost") > 0 and pick > 0 and origin > 0 and info > 0 and last("mine point or") == 0)):
        if last("self") > 0 and last("self") >= concrete and item == 0:
            return "cancel"
        return "clarify"
    if name == 0 and travel > 0 and direction > 0 and location == 0:
        return "clarify"
    # Resolve a single spoken reference. The host verifies whether an
    # exclusion actually leaves a single authorized alternative.
    if name > 0 and not (spatial > 0 and (role == "relative" or spatial > name and (edit > name and edit < spatial or pick > name and pick < spatial and location > name))):
        if two and info > name and last("if compare or") > first_name and last("if compare or") > edit:
            return "clarify"
        if colour > 0 and side > 0 and edit + undo + reverse == 0:
            return "clarify"
        if last("effector") > name and not two and second == 0 and role != "named":
            return "clarify"
        invert = score("invert") > 0
        if two:
            if last("mine") > name and last("destination") > first_name and last("destination") < name:
                invert = True
            elif reverse > first_name and reverse < last("prefer") and last("prefer") < name and last("stop") > first_name:
                invert = False
            elif last("defer") > name and boundary > first_name and edit < boundary and pick < boundary:
                invert = True
            elif first("from") > 0 and first("from") < first_name and last("number") > 0 and side > 0:
                invert = True
            elif reverse > first_name and reverse < name:
                invert = reverse >= last("cut repair but query") and last("request") < reverse
            elif reverse > name or last("effector") > name:
                invert = True
            elif edit > first_name or (reverse > 0 and reverse < first_name):
                invert = False
            elif last("connect") > 0 and reverse == 0 and direct <= first_name:
                return "clarify"
            elif last("query") > name and last("ask") > 0 and not selection:
                return "clarify"
        else:
            if last("other") > 0 and (reverse > 0 or second > name):
                invert = True
            elif last("except reject begin") > 0 and (edit < last("except reject begin") or last("except reject begin") > name):
                invert = True
            elif last("neg") > 0 and (last("neg") < name and last("neg") >= boundary):
                if pick < reverse or score("invert") > 0:
                    invert = True
                else:
                    return "cancel"
            elif last("neg") == 0:
                invert = False
        if name == red:
            return "!red" if invert else "red"
        if name == blue:
            return "!blue" if invert else "blue"
        if name == left:
            return "!left" if invert else "left"
        return "!right" if invert else "right"

    # Distinguish point of view from the recipient. Stick to direct cues when
    # unambiguous, use the two additional projections for conflicting cues.
    if relative == 0 or not is_item and not selection and not actual_request:
        return "clarify"
    if last("actor_loc") > 0 and last("player_loc") > 0 and reverse == 0 and last("connect or query") > 0:
        return "clarify"
    if location == 0 and direction == 0 and last("cost") == 0:
        if effort == 0 or origin == 0 or not selection or delta <= 15:
            return "clarify"
    if origin == 0 and direction != 0 and last("cost") == 0:
        return "clarify"
    if last("self") > 0 and direction == 0 and location == 0 and last("cost") == 0:
        return "cancel"
    speaker = score("owner") > 0
    # Bind a spatial preposition to the nearest participant in that clause.
    # A recipient in the following clause must not change the reference frame.
    a = first("actor actor_loc")
    b = first("player player_loc")
    source = last("from")
    anchor = first("near far here")
    if location == 0 and source > 0 and anchor > source and anchor - source <= 3 and (a > source and a < anchor or b > source and b < anchor):
        speaker = b > source and b < anchor
    elif location > 0 and edit < location and reverse < location:
        speaker = last("player_loc") > last("actor_loc")
    elif origin > 0 and first("from") > 0 and last("from") < origin and origin - last("from") <= 2:
        speaker = last("player_loc player") > last("actor_loc actor")
    elif score("owner") <= 8 and score("owner") >= -8 and origin != 0:
        speaker = last("player_loc player") > last("actor_loc actor")
    # The same utterance can mention both people. Prefer the participant
    # next to the final direction word over an earlier effort comparison.
    if direction > 0 and origin == direction + 1 and location == 0 and last("from") < direction and last("request destination") < direction:
        if last("near far") == direction and last("player") > 0 and last("actor") > 0:
            speaker = last("player") == origin
    if last("here") > location and location > 0 and last("here") > boundary and reverse < location and boundary > location and last("destination") > last("here") and last("actor player") < last("here"):
        speaker = False
    distant = score("remote") > 0
    if location > 0 and reverse > first("actor_loc player_loc") and location > reverse and last("actor_loc") > 0 and last("player_loc") > 0:
        speaker = last("player_loc") < last("actor_loc")
    if direction > 0:
        distant = last("far") > closeness
    if last("far") > 0 and last("far") < pick and last("cost") > last("far") and score("remote") < 0 and first("cost") < last("far"):
        distant = False
    if last("cost") > 0 and last("far") > 0 and score("remote") < 0:
        if last("far") < last("cost") and (last("far") < boundary and last("cost") > boundary or first("neg") > 0 and first("neg") < last("far")) or last("far") < edit or (last("cost") < last("far") and last("far") > last("effort") and last("far") > origin):
            distant = False
    if last("far") > boundary and boundary > 0 and first("cost") > 0 and first("cost") < boundary and origin < boundary:
        distant = False
    if direction == 0 and location > 0 and score("remote") < 20:
        distant = False
    if last("far") > 0 and (last("far") < location and boundary < location and boundary > last("far") and last("cost") > last("far")):
        distant = False
    if last("far") > closeness and a > 0 and a == last("far") + 1 and first("player") < last("far") and first("player") > 0 and location == 0:
        speaker = False
    if location > 0 and location > direction and (edit > direction and edit < location or pick > direction and pick < location) and second == 0:
        distant = False
    if location > boundary and boundary > direction and boundary > 0 and second == 0:
        distant = False
    if last("cost") > boundary and boundary > direction and boundary > 0 and second == 0 and last("ask") < last("cost"):
        distant = False
    if last("far") > boundary and boundary > first("far") and first("far") > 0 and last("far") > last("cost") and last("repair") < last("far"):
        distant = True
    if last("cost") > direction and first("cost") > 0 and first("cost") < direction and direction < pick and pick < last("cost"):
        distant = False
    if direction > 0 and direction > first("near here far") and pick < direction and pick > first("near here far"):
        distant = last("far") > closeness
    if direction > 0 and first("ask") > 0 and first("ask") < direction and last("cost") > direction and last("cost") > last("effort") and last("far") == direction:
        distant = False
    if last("far") > 0 and closeness == 0 and last("neg") == 0 and last("cost") == 0 and edit == 0 and location > last("far") and pick < location:
        distant = True
    if last("reject") > 0 and last("reject") < first("one") and first("one") < relative and pick < relative:
        second = relative + 1
    if second > relative or (last("except reject") > 0 and last("except reject") >= relative and edit <= relative and pick < relative):
        # The alternate of the nearest item is not necessarily the farthest.
        # Invert the *named base* at bind time and require exactly two items.
        if direction == 0 and location == 0:
            return "!player_cost" if speaker else "!actor_cost"
        if speaker:
            return "!player_far" if last("far") > closeness and last("far") > location else "!player_near"
        return "!actor_far" if last("far") > closeness and last("far") > location else "!actor_near"
    if direction == 0 and location == 0 and not distant and second == 0:
        return "player_cost" if speaker else "actor_cost"
    if speaker:
        return "player_far" if distant else "player_near"
    return "actor_far" if distant else "actor_near"
