import pandas as pd
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime
import numpy as np


class DataLayer:
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.diagnoses = pd.read_csv(self.data_dir / "diagnoses.csv")
        self.medications = pd.read_csv(self.data_dir / "medications.csv")
        self.vitals = pd.read_csv(self.data_dir / "vitals.csv")
        self.notes = pd.read_csv(self.data_dir / "notes.csv")
        self.wounds = pd.read_csv(self.data_dir / "wounds.csv")
        self.oasis = pd.read_csv(self.data_dir / "oasis.csv")
    
    @staticmethod
    def _extract_assessment_code(value: str) -> int:
        """Extract numeric code from OASIS assessment description like '2 - SOMEONE MUST ASSIST...'"""
        if pd.isna(value):
            return None
        if isinstance(value, int):
            return value
        # Extract the numeric code before the first dash
        value_str = str(value).strip()
        if value_str and value_str[0].isdigit():
            code = value_str.split('-')[0].strip()
            return int(code)
        return None
    
    @staticmethod
    def _convert_to_python_types(obj: Any) -> Any:
        """Convert numpy types to Python native types for JSON serialization."""
        if isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, dict):
            return {k: DataLayer._convert_to_python_types(v) for k, v in obj.items()}
        elif isinstance(obj, (list, tuple)):
            return [DataLayer._convert_to_python_types(item) for item in obj]
        return obj
    
    def get_patient_diagnoses(self, patient_id: int) -> List[Dict[str, Any]]:
        patient_diags = self.diagnoses[self.diagnoses["patient_id"] == patient_id]
        result = []
        for _, row in patient_diags.iterrows():
            result.append({
                "diagnosis": str(row["diagnosis_description"]),
                "code": str(row["diagnosis_code"]),
                "episode_id": int(row["episode_id"]),
                "source": "Diagnoses"
            })
        return result
    
    def get_patient_medications(self, patient_id: int) -> List[Dict[str, Any]]:
        patient_meds = self.medications[self.medications["patient_id"] == patient_id]
        result = []
        for _, row in patient_meds.iterrows():
            result.append({
                "medication_name": str(row["medication_name"]),
                "frequency": str(row["frequency"]),
                "classification": str(row["classification"]),
                "reason": str(row["reason"]),
                "episode_id": int(row["episode_id"]),
                "source": "Medications"
            })
        return result
    
    def get_patient_vitals(self, patient_id: int) -> List[Dict[str, Any]]:
        patient_vitals = self.vitals[self.vitals["patient_id"] == patient_id].copy()
        patient_vitals["visit_date"] = pd.to_datetime(patient_vitals["visit_date"])
        patient_vitals = patient_vitals.sort_values("visit_date", ascending=False)
        result = []
        for _, row in patient_vitals.iterrows():
            result.append({
                "vital_type": str(row["vital_type"]),
                "reading": str(row["reading"]),
                "min_value": float(row["min_value"]) if pd.notna(row["min_value"]) else None,
                "max_value": float(row["max_value"]) if pd.notna(row["max_value"]) else None,
                "visit_date": row["visit_date"].strftime("%Y-%m-%d"),
                "episode_id": int(row["episode_id"]),
                "source": "Vitals"
            })
        return result
    
    def get_patient_notes(self, patient_id: int) -> List[Dict[str, Any]]:
        patient_notes = self.notes[self.notes["patient_id"] == patient_id].copy()
        patient_notes["note_date"] = pd.to_datetime(patient_notes["note_date"])
        patient_notes = patient_notes.sort_values("note_date", ascending=False)
        result = []
        for _, row in patient_notes.iterrows():
            result.append({
                "note_type": str(row["note_type"]),
                "note_text": str(row["note_text"]),
                "note_date": row["note_date"].strftime("%Y-%m-%d %H:%M:%S"),
                "episode_id": int(row["episode_id"]),
                "source": "Clinical Notes"
            })
        return result
    
    def get_patient_wounds(self, patient_id: int) -> List[Dict[str, Any]]:
        patient_wounds = self.wounds[self.wounds["patient_id"] == patient_id].copy()
        patient_wounds["visit_date"] = pd.to_datetime(patient_wounds["visit_date"])
        patient_wounds = patient_wounds.sort_values("visit_date", ascending=False)
        result = []
        for _, row in patient_wounds.iterrows():
            result.append({
                "description": str(row["description"]),
                "location": str(row["location"]),
                "onset_date": str(row["onset_date"]),
                "visit_date": row["visit_date"].strftime("%Y-%m-%d"),
                "episode_id": int(row["episode_id"]),
                "source": "Wounds"
            })
        return result
    
    def get_patient_oasis(self, patient_id: int) -> List[Dict[str, Any]]:
        patient_oasis = self.oasis[self.oasis["patient_id"] == patient_id].copy()
        patient_oasis["assessment_date"] = pd.to_datetime(patient_oasis["assessment_date"])
        patient_oasis = patient_oasis.sort_values("assessment_date", ascending=False)
        result = []
        for _, row in patient_oasis.iterrows():
            result.append({
                "assessment_type": str(row["assessment_type"]),
                "assessment_date": row["assessment_date"].strftime("%Y-%m-%d"),
                "grooming": self._extract_assessment_code(row["grooming"]),
                "bathing": self._extract_assessment_code(row["bathing"]),
                "toilet_transfer": self._extract_assessment_code(row["toilet_transfer"]),
                "transfer": self._extract_assessment_code(row["transfer"]),
                "ambulation": self._extract_assessment_code(row["ambulation"]),
                "source": "OASIS Assessment"
            })
        return result
    
    def get_patient_data(self, patient_id: int) -> Dict[str, Any]:
        return {
            "patient_id": int(patient_id),
            "diagnoses": self.get_patient_diagnoses(patient_id),
            "medications": self.get_patient_medications(patient_id),
            "vitals": self.get_patient_vitals(patient_id),
            "notes": self.get_patient_notes(patient_id),
            "wounds": self.get_patient_wounds(patient_id),
            "oasis": self.get_patient_oasis(patient_id)
        }
    
    def get_available_patients(self) -> List[int]:
        patient_ids = set()
        patient_ids.update(self.diagnoses["patient_id"].unique())
        patient_ids.update(self.medications["patient_id"].unique())
        patient_ids.update(self.vitals["patient_id"].unique())
        patient_ids.update(self.notes["patient_id"].unique())
        patient_ids.update(self.wounds["patient_id"].unique())
        patient_ids.update(self.oasis["patient_id"].unique())
        # Convert numpy types to Python int
        return sorted([int(pid) for pid in patient_ids])
