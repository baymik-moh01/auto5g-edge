"""Simulation de mouvement d'un vehicule (point-vehicule, carte 200 x 200 m).

Contrat : contracts/simulation.md. Le simulateur possede le mouvement ;
Edge possede les decisions. Aucune dependance reseau ici.

Le module est volontairement synchrone et sans thread : l'appelant fait
avancer le temps avec step(dt). Cela rend les tests deterministes.
"""
from __future__ import annotations

import math
import threading
from dataclasses import dataclass, field

MAP_SIZE = 200.0
EPS = 1e-6

# Vecteurs unitaires : x vers l'est, y vers le nord.
DIRECTIONS = {
    "EAST": (1.0, 0.0),
    "WEST": (-1.0, 0.0),
    "NORTH": (0.0, 1.0),
    "SOUTH": (0.0, -1.0),
}

# Cibles par defaut des commandes (api.md).
DEFAULT_TARGETS = {"STOP": 0.0, "SLOW_DOWN": 3.0, "RESUME": 10.0}


@dataclass(frozen=True)
class VehicleConfig:
    vehicle_id: str
    x: float
    y: float
    direction: str
    normal_speed: float = 10.0
    battery: float = 100.0
    # Modele d'acceleration (a documenter dans vehicles/README.md).
    decel_mps2: float = 5.0   # freinage : 10 -> 0 en 2 s, 10 -> 3 en 1,4 s
    accel_mps2: float = 2.0   # reprise  :  0 -> 10 en 5 s, 3 -> 10 en 3,5 s
    battery_drain_pct_s: float = 0.01


# Trajectoires du contrat (simulation.md).
DEFAULT_VEHICLES = {
    "CAR-01": VehicleConfig("CAR-01", x=20.0, y=100.0, direction="EAST"),
    "CAR-02": VehicleConfig("CAR-02", x=100.0, y=20.0, direction="NORTH"),
}


@dataclass
class CommandResult:
    """Fin d'execution d'une commande, a remonter a Edge par un ACK."""
    command_id: str
    status: str            # "COMPLETED" ou "FAILED"
    speed_mps: float
    reason: str | None = None


@dataclass
class _ActiveCommand:
    command_id: str
    action: str
    target_speed: float


@dataclass
class Vehicle:
    config: VehicleConfig
    x: float = 0.0
    y: float = 0.0
    speed: float = 0.0
    target_speed: float = 0.0
    battery: float = 100.0
    at_boundary: bool = False
    active: _ActiveCommand | None = None
    _lock: threading.RLock = field(default_factory=threading.RLock, repr=False)

    def __post_init__(self) -> None:
        if self.config.direction not in DIRECTIONS:
            raise ValueError(f"direction invalide: {self.config.direction}")
        self.reset()

    # ------------------------------------------------------------------ etat
    def reset(self) -> None:
        """Remet le vehicule dans son etat initial (entre deux runs)."""
        with self._lock:
            c = self.config
            self.x, self.y = c.x, c.y
            self.speed = c.normal_speed
            self.target_speed = c.normal_speed
            self.battery = c.battery
            self.at_boundary = False
            self.active = None

    @property
    def vehicle_id(self) -> str:
        return self.config.vehicle_id

    @property
    def direction(self) -> str:
        return self.config.direction

    @property
    def status(self) -> str:
        """MOVING / SLOWING / STOPPED (definition documentee dans le README)."""
        with self._lock:
            if self.speed <= EPS:
                return "STOPPED"
            if self.speed > self.target_speed + EPS:
                return "SLOWING"
            return "MOVING"

    # --------------------------------------------------------------- commandes
    def apply_command(self, command_id: str, action: str,
                      target_speed: float | None = None) -> CommandResult | None:
        """Demarre l'execution d'une commande.

        Si une commande etait encore en cours, elle est remplacee et
        retournee en FAILED (reason="superseded"). Une commande dont la cible
        est deja atteinte se termine immediatement au prochain step().
        """
        if action not in DEFAULT_TARGETS:
            raise ValueError(f"action inconnue: {action}")
        if target_speed is None:
            target_speed = DEFAULT_TARGETS[action]
        if not math.isfinite(target_speed) or target_speed < 0:
            raise ValueError(f"vitesse cible invalide: {target_speed}")
        with self._lock:
            superseded = None
            if self.active is not None:
                superseded = CommandResult(self.active.command_id, "FAILED",
                                           self.speed, "superseded")
            self.active = _ActiveCommand(command_id, action, target_speed)
            self.target_speed = target_speed
            return superseded

    # ---------------------------------------------------------------- mouvement
    def step(self, dt: float) -> list[CommandResult]:
        """Avance la simulation de dt secondes. Retourne les commandes terminees."""
        results: list[CommandResult] = []
        if dt <= 0:
            return results
        with self._lock:
            c = self.config

            # 1. Vitesse : rampe vers la cible (sans depassement).
            if self.speed > self.target_speed:
                self.speed = max(self.target_speed, self.speed - c.decel_mps2 * dt)
            elif self.speed < self.target_speed:
                self.speed = min(self.target_speed, self.speed + c.accel_mps2 * dt)

            # 2. Position : arret a la limite de la carte, pas de teleportation.
            ux, uy = DIRECTIONS[c.direction]
            nx = self.x + ux * self.speed * dt
            ny = self.y + uy * self.speed * dt
            if not (0.0 <= nx <= MAP_SIZE and 0.0 <= ny <= MAP_SIZE):
                nx = min(max(nx, 0.0), MAP_SIZE)
                ny = min(max(ny, 0.0), MAP_SIZE)
                self.speed = 0.0
                self.target_speed = 0.0
                self.at_boundary = True
            self.x, self.y = nx, ny

            # 3. Batterie : decharge lente, jamais sous 0.
            self.battery = max(0.0, self.battery - c.battery_drain_pct_s * dt)

            # 4. Fin de commande.
            if self.active is not None:
                if abs(self.speed - self.active.target_speed) <= EPS:
                    results.append(CommandResult(self.active.command_id,
                                                 "COMPLETED", self.speed))
                    self.active = None
                elif self.at_boundary:
                    # Cible > 0 impossible a atteindre : vehicule bloque au bord.
                    results.append(CommandResult(self.active.command_id, "FAILED",
                                                 self.speed, "boundary_reached"))
                    self.active = None
        return results

    # ------------------------------------------------------------------ payload
    def snapshot(self) -> dict:
        """Etat courant (sans sequence ni timestamp, ajoutes par l'agent)."""
        with self._lock:
            return {
                "vehicle_id": self.vehicle_id,
                "x": round(self.x, 3),
                "y": round(self.y, 3),
                "speed_mps": round(self.speed, 3),
                "direction": self.direction,
                "battery": round(self.battery, 1),
                "status": self.status,
            }
