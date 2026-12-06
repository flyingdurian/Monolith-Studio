"""Read-only studio spatial program, not scene art or activity telemetry.
Separates authorized project roles, reserved capacity and independently
composed connected spaces. No generated actor, task, geometry or navigation.
"""
import argparse
import json
from pathlib import Path
from studio_layout import roster, need

CAPACITIES = {6: 'small', 8: 'medium', 10: 'large', 12: 'large'}


def recommend_capacity(agent_count):
    need(type(agent_count) is int and 0 <= agent_count <= 12,
         'agent count outside supported planning profiles (0–12)')
    return next(n for n in CAPACITIES if agent_count <= n)


def space_program(project, capacity=None, director_role='director'):
    """Suggested allocation only. Never mutate project/roster or establish physical seats.

    The director is a human-owner role if configured, not an agent capacity slot.
    An empty slot has no role and no activity. No inferred actors or break states.
    All larger profiles have one dedicated logical office per capacity slot and a
    continuous common hub per floor. Room edges are inspection links, NOT walk paths.
    The small profile keeps a shared headquarters rather than replacing its art.
    """
    ids = roster(project)
    need(isinstance(project.get('repo'), str) and project['repo'], 'project scope required')
    need(director_role is None or director_role == 'director', 'explicit director role or none required')
    agents = [r for r in ids if r != director_role]
    director = director_role if director_role in ids else None
    if capacity is None:
        capacity = recommend_capacity(len(agents))
    need(type(capacity) is int and capacity in CAPACITIES, 'capacity must be 6, 8, 10 or 12')
    need(len(agents) <= capacity, 'configured agents exceed proposed capacity')
    floors = []
    rooms = []
    links = []
    slots = []
    def room(ident, floor, kind, **kw):
        rooms.append(dict(id=ident, floor=floor, kind=kind, **kw))
        return ident
    def connect(a, b):
        links.append(dict(a=a, b=b, mode='inspection-only'))
    # Medium: one architectural floor, two distinct work wings for readability.
    # Large: two architectural floors; first floor has shared facilities/director.
    groups = [capacity] if capacity <= 8 else [capacity//2, capacity-capacity//2]
    counter = 0
    for i, count in enumerate(groups, start=1):
        f = 'floor-'+str(i)
        hub = room(f+'-hub', f, 'shared-headquarters' if capacity == 6 else 'common-hub')
        floor = dict(id=f, hub=hub, office_capacity=count, wings=[])
        floors.append(floor)
        if i == 1:
            if capacity > 6:
                connect(hub, room('director-office', f, 'director-office', role=director))
                for amenity in (('meeting-room', 'lounge') if capacity > 8 else ('meeting-room', 'kitchen', 'lounge')):
                    connect(hub, room(amenity, f, amenity))
            else:
                # Existing HQ contains the shared desk, meeting and lounge; no invented room.
                floor['director_role'] = director
        else:
            connect(floors[i-2]['hub'], hub)
            connect(hub, room(f+'-break-area', f, 'break-area'))
            connect(hub, room('kitchen', f, 'kitchen'))
        for j in range(count):
            counter += 1
            role = agents[counter-1] if counter <= len(agents) else None
            sid = 'agent-seat-'+str(counter)
            office = hub if capacity == 6 else room('office-'+str(counter), f, 'agent-office', slot=sid)
            if office != hub:connect(hub, office)
            slots.append(dict(id=sid, role=role, room=office, floor=f,
                              status='proposed-assignment' if role else 'vacant'))
        # Suggested wings are scene grouping hints, NOT tile dimensions/geometry.
        floor['wings'] = [list(range(counter-count+1, counter+1))] if count != 8 else [list(range(1,5)), list(range(5,9))]
    return dict(version='0.1', project=project['repo'], profile=CAPACITIES[capacity],
                agent_capacity=capacity, configured_agents=len(agents), vacant_capacity=capacity-len(agents),
                director_role=director, director_in_agent_capacity=False,
                floors=floors, rooms=rooms, links=links, agent_slots=slots,
                physical_layout_verified=False, creative_status='proposal-only',
                activity_telemetry=False, production_navigation=False,
                notice='Spatial planning only. Rooms, seats and links are not artwork, physical clearance, staffing or agent activity. Existing small headquarters stays unchanged.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    parser.add_argument('--capacity',type=int,choices=CAPACITIES)
    args=parser.parse_args()
    print(json.dumps(space_program(json.loads(args.project.read_text()),args.capacity),indent=2))

if __name__=='__main__':main()
