
import enum

from pydantic import BaseModel


class EnemyAttributes(BaseModel):
    max_hp : int
    attack : int
    defense : int
    magic_resistance : int
    speed : int
    cost : int
    block_count : int
    is_unblockable : bool
    attack_speed : int
    respawn_time : float
    life_points : int
    status_immunity : StatusImmunity


class StatusImmunity(BaseModel):
    stun_immune : bool 
    frozen_immune : bool
    sleep_immune : bool
    silence_immune : bool
    levitate_immune : bool
    disarm_immune : bool
    fear_immune : bool
    palsy_immune : bool
    attract_immune : bool
    teleport_immune : bool
    groundbound_immune : bool


class EnemyTag(enum.Enum):
    APPARITION = "apparition"
    INFECTED = "infected"
    ARTS_CREATION = "arts_creation"
    COLLAPSAL = 'collapsal'
    DRONE = "drone"
    ORIGINUM = "originum"
    POSSESSED = "possessed"
    SARKAZ = "sarkaz"
    SEA = "sea_monster"
    BEAST = "wild_beast"


class Blackboard(BaseModel):
    key : str
    value : float


class EnemySkill(BaseModel):
    prefabkey : str
    priority : int
    cooldown : float
    init_cooldown : float
    sp_cost : int
    blackboard : list[Blackboard]


class Enemy(BaseModel):
    enemy_id : str
    level : int
    name : str
    description : str
    skills : list[EnemySkill]
    tags : list[EnemyTag]
    level_type : str
    attributes : EnemyAttributes