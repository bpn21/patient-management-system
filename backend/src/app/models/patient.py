import enum
from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class BloodGroup(str, enum.Enum):
    A_POS = "A+"
    A_NEG = "A-"
    B_POS = "B+"
    B_NEG = "B-"
    AB_POS = "AB+"
    AB_NEG = "AB-"
    O_POS = "O+"
    O_NEG = "O-"


class PatientStatus(str, enum.Enum):
    PENDING = "Pending"
    CHECKED = "Checked"
    FAILED = "Failed"


def utc_now_nativ():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Patient(db.Model):
    __tablename__ = "patients"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    notes = db.Column(db.Text, nullable=True)
    check_datetime = db.Column(db.DateTime, nullable=False)
    blood_group = db.Column(db.Enum(BloodGroup), nullable=True)
    status = db.Column(
        db.Enum(PatientStatus), nullable=False, default=PatientStatus.PENDING
    )
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now_nativ)
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now_nativ,
        onupdate=utc_now_nativ,
    )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "age": self.age,
            "notes": self.notes,
            "check_datetime": (
                self.check_datetime.isoformat() if self.check_datetime else None
            ),
            "blood_group": self.blood_group.value if self.blood_group else None,
            "status": self.status.value if self.status else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
