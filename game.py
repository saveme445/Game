"""Minimal authoritative text RPG. Python 3.10+, standard library only."""
from dataclasses import asdict, dataclass, field
import json
import math
import random

ATTRIBUTES = tuple('STR END CON AGI DEX BAL REF SPD VIS HEA SML TCH TAS PER SPA INT MEM LRN CRE FOC JDG ADP PLN ITU WIL RES SCT PAT EMR CRG CHA EMP COM PSN NEG DCP LED SOC MANA_CAP MANA_REC MANA_OUT MANA_CTL MANA_SEN'.split())
PERSONALITY = tuple('openness conscientiousness extraversion agreeableness neuroticism curiosity ambition risk_taking altruism honesty loyalty greed aggression independence competitiveness sociability'.split())
HOME, WILD = 'World/Home', 'World/Wilderness'
ROOMS = tuple(HOME + '/' + x for x in ('LivingRoom', 'Kitchen', 'Bathroom', 'Bedroom'))
LODGE = 'World/Residents/Lodging'
ITEMS = ('food', 'stone', 'wood', 'ridgeback_scale', 'ridgeback_hide', 'lab_pack', 'lab_coat', 'short_sword', 'spear', 'padded_coat', 'greatsword', 'dagger', 'staff', 'bow', 'arrow')


def scores(keys):
    return dict.fromkeys(keys, 50)


def check_scores(values, keys, maximum=100):
    if set(values) != set(keys) or any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= maximum for v in values.values()):
        raise ValueError('Invalid scores')


def normalize_interests(weights):
    if any(not isinstance(k, str) or not k.strip() or type(v) not in (int, float) or not math.isfinite(v) or v < 0 for k, v in weights.items()):
        raise ValueError('Invalid interest weights')
    total = sum(weights.values())
    if not total:
        return {'undiscovered': 100.0}
    kept = {k: v for k, v in weights.items() if v > 0 and v / total >= .05}
    if not kept:
        return {'undiscovered': 100.0}
    return {k: 100 * v / sum(kept.values()) for k, v in kept.items()}


def check_inventory(items):
    if any(k not in ITEMS or type(v) is not int or v < 0 for k, v in items.items()):
        raise ValueError('Invalid inventory')


@dataclass
class Character:
    id: str
    name: str
    luck: int  # private; only trusted engine events may change it
    attributes: dict = field(default_factory=lambda: scores(ATTRIBUTES))
    conditioning: dict = field(default_factory=lambda: dict.fromkeys(ATTRIBUTES, 1.0))
    personality: dict = field(default_factory=lambda: scores(PERSONALITY))
    interests: dict = field(default_factory=lambda: {'undiscovered': 100.0})
    skills: dict = field(default_factory=dict)
    occupations: list = field(default_factory=list)
    identity: str = ''
    beliefs: dict = field(default_factory=dict)
    memory: list = field(default_factory=list)
    goals: list = field(default_factory=list)
    location: str = HOME
    inventory: dict = field(default_factory=lambda: {'food': 1})
    hp: float = 100
    combat_hp_cap: int | None = None
    species: str = "human"
    stamina: float = 100
    hunger: float = 0
    mana: float = 50
    happiness: float = 50
    stress: float = 0
    boredom: float = 0
    satisfaction: float = 50
    motivation: float = 50

    def __post_init__(self):
        if not isinstance(self.id, str) or not self.id.strip() or not isinstance(self.name, str) or not self.name.strip():
            raise ValueError('Invalid character identity')
        if type(self.luck) is not int or not 0 <= self.luck <= 100 or self.location not in (HOME, WILD, *ROOMS, LODGE):
            raise ValueError('Invalid luck or location')
        __import__("species_stats").validate(self.species,self.attributes,ATTRIBUTES)
        check_scores(self.conditioning, ATTRIBUTES, 1)
        check_scores(self.personality, PERSONALITY)
        check_scores(self.skills, self.skills.keys())
        check_inventory(self.inventory)
        self.interests = normalize_interests(self.interests)
        if self.combat_hp_cap is not None and (type(self.combat_hp_cap) is not int or not 1<=self.combat_hp_cap<=1000000):raise ValueError("Invalid combat HP cap")
        if type(self.hp) not in (int,float) or not math.isfinite(self.hp) or not 0<=self.hp<=self.max_hp:raise ValueError("Invalid health")
        for v in (self.hunger, self.happiness, self.stress, self.boredom, self.satisfaction, self.motivation):
            if type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 100:
                raise ValueError('Invalid condition')
        for v, limit in ((self.stamina, self.max_stamina), (self.mana, self.attributes['MANA_CAP'])):
            if type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= limit:
                raise ValueError('Invalid resource')

    @property
    def max_hp(self):return self.combat_hp_cap if self.combat_hp_cap is not None else 100

    @property
    def max_stamina(self):
        return 50 + self.attributes['END']

    @classmethod
    def create(cls, id, name, rng, **kwargs):
        attributes = kwargs.get('attributes', scores(ATTRIBUTES))
        kwargs.setdefault('stamina', 50 + attributes['END'])
        kwargs.setdefault('mana', attributes['MANA_CAP'])
        return cls(id, name, rng.randint(0, 100), **kwargs)

    def effective(self, key):
        return self.attributes[key] * (.5 + .5 * self.conditioning[key])


class World:
    def __init__(self, characters):
        self.characters = {c.id: c for c in characters}
        if len(self.characters) != len(characters):
            raise ValueError('Duplicate character ID')
        self.ground = {HOME: {}, WILD: {'food': 12, 'stone': 20, 'wood': 12}}
        self.minute = 0

    def observe(self, actor):
        c = self.characters[actor]
        own = {k: v for k, v in asdict(c).items() if k != 'luck'}
        return {'minute': self.minute, 'location': c.location, 'self': own,
                'nearby': [{'id': x.id, 'name': x.name} for x in self.characters.values() if x.id != actor and x.location == c.location],
                'ground': dict(self.ground[c.location]), 'destinations': [WILD if c.location == HOME else HOME],
                'actions': ['observe', 'move', 'gather', 'pick_up', 'drop', 'eat', 'rest', 'wait', 'give'] if c.hp > 0 else ['observe']}

    def change_luck(self, actor, delta):
        """Trusted event hook; deliberately not a player action."""
        if type(delta) is not int:
            raise ValueError('Luck change must be integer')
        c = self.characters[actor]
        c.luck = max(0, min(100, c.luck + delta))

    def act(self, actor, action):
        def result(ok, message, minutes=0):
            return {'ok': ok, 'message': message, 'minutes': minutes}
        if actor not in self.characters or not isinstance(action, dict):
            return result(False, 'Invalid actor or action')
        c = self.characters[actor]
        verb = action.get('action')
        if verb == 'observe':
            return dict(result(True, 'Observed'), observation=self.observe(actor))
        if c.hp <= 0:
            return result(False, 'Character cannot act')
        item = action.get('item')
        qty = action.get('quantity', 1)
        if type(qty) is not int or qty != 1:
            return result(False, 'Only one item per action in this prototype')
        minutes, cost = 10, 0
        if verb == 'move':
            dest = action.get('destination')
            if dest not in (HOME, WILD) or dest == c.location:
                return result(False, 'Invalid destination')
            cost, minutes = 5, 30
        elif verb in ('gather', 'pick_up'):
            if item not in ITEMS or self.ground[c.location].get(item, 0) < 1 or (verb == 'gather' and c.location != WILD):
                return result(False, 'Resource unavailable')
            cost, minutes = (4, 15) if verb == 'gather' else (1, 5)
        elif verb in ('drop', 'give'):
            if item not in ITEMS or c.inventory.get(item, 0) < 1:
                return result(False, 'Item unavailable')
            if verb == 'give':
                target = action.get('target')
                if not isinstance(target, str) or target not in self.characters or target == actor or self.characters[target].location != c.location:
                    return result(False, 'Recipient unavailable')
        elif verb == 'eat':
            if c.inventory.get('food', 0) < 1:
                return result(False, 'No food')
            minutes = 15
        elif verb in ('rest', 'wait'):
            minutes = 60 if verb == 'rest' else 30
        else:
            return result(False, 'Unknown action')
        if c.stamina < cost:
            return result(False, 'Insufficient stamina')
        c.stamina -= cost
        if verb == 'move':
            c.location = dest
        elif verb in ('gather', 'pick_up'):
            self.ground[c.location][item] -= 1
            c.inventory[item] = c.inventory.get(item, 0) + 1
        elif verb in ('drop', 'give'):
            c.inventory[item] -= 1
            dest_inventory = self.ground[c.location] if verb == 'drop' else self.characters[target].inventory
            dest_inventory[item] = dest_inventory.get(item, 0) + 1
        elif verb == 'eat':
            c.inventory['food'] -= 1
            c.hunger = max(0, c.hunger - 30)
        elif verb == 'rest':
            c.stamina = min(c.max_stamina, c.stamina + (20 if c.location == HOME else 10))
        self.minute += minutes
        for x in self.characters.values():
            x.hunger = min(100, x.hunger + minutes / 30)
        return result(True, verb + ' completed', minutes)

    def dumps(self):
        """Private save; never send to a player/agent client."""
        return json.dumps({'version': 1, 'minute': self.minute, 'ground': self.ground,
                           'characters': [asdict(c) for c in self.characters.values()]}, allow_nan=False)

    @classmethod
    def loads(cls, data):
        state = json.loads(data)
        if state['version'] != 1 or type(state['minute']) is not int or state['minute'] < 0 or set(state['ground']) != {HOME, WILD}:
            raise ValueError('Invalid save')
        for items in state['ground'].values():
            check_inventory(items)
        world = cls([Character(**c) for c in state['characters']])
        world.minute, world.ground = state['minute'], state['ground']
        return world


def main():
    rng = random.Random()
    world = World([Character.create('a', 'Alden', rng), Character.create('b', 'Beren', rng)])
    print('Local test console. Both characters use the same interface. Enter JSON actions; quit exits.')
    print('Example: {"action":"move","destination":"World/Wilderness"}')
    while True:
        actor = input('Character (a/b, or quit): ').strip()
        if actor == 'quit':
            break
        if actor not in world.characters:
            print('Unknown character'); continue
        print(json.dumps(world.observe(actor), ensure_ascii=False, indent=2))
        try:
            action = json.loads(input('Action JSON: '))
        except (ValueError, EOFError):
            print('Invalid JSON'); continue
        print(world.act(actor, action))


if __name__ == '__main__':
    main()
