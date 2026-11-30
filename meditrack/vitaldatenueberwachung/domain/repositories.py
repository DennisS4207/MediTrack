
from abc import ABC, abstractmethod
from uuid import UUID

from .model import Vitalmessung, Grenzwertregel, Vitaltyp


class VitalmessungRepository(ABC):

    @abstractmethod
    def speichern(self, messung: Vitalmessung) -> None:
        pass

    @abstractmethod
    def finde_nach_id(
        self,
        messung_id: UUID
    ) -> Vitalmessung | None:
        pass

    @abstractmethod
    def finde_nach_patient(
        self,
        patient_id: UUID
    ) -> list[Vitalmessung]:
        pass


class GrenzwertregelRepository(ABC):

    @abstractmethod
    def speichern(self, regel: Grenzwertregel) -> None:
        pass

    @abstractmethod
    def finde_nach_vitaltyp(
        self,
        vitaltyp: Vitaltyp
    ) -> list[Grenzwertregel]:
        pass
