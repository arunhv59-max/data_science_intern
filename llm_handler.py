import os
import json
from typing import Dict, List, Any
from datetime import datetime
import re
from dotenv import load_dotenv

load_dotenv()


class LLMHandler:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model = os.getenv("GEMINI_MODEL", "gemini-pro")
        self.use_gemini = bool(self.api_key)
        
        if self.use_gemini:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self.client = genai
            except ImportError:
                print("Google GenerativeAI package not installed. Using fallback implementation.")
                self.use_gemini = False
    
    def generate_summary_with_citations(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        if self.use_gemini:
            return self._generate_with_gemini(patient_data)
        else:
            return self._generate_with_fallback(patient_data)
    
    def _generate_with_gemini(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            context = self._format_patient_context(patient_data)
            prompt = self._create_prompt(context, patient_data)
            model = self.client.GenerativeModel(self.model)
            response = model.generate_content(
                prompt,
                generation_config=self.client.types.GenerationConfig(
                    temperature=0.7,
                    max_output_tokens=2000,
                )
            )
            summary_text = response.text
            citations = self._extract_citations(summary_text, patient_data)
            return {
                "summary": summary_text,
                "citations": citations
            }
        except Exception as e:
            print(f"Error calling Gemini API: {str(e)}")
            return self._generate_with_fallback(patient_data)
    
    def _generate_with_fallback(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        summary_parts = []
        citations = []
        patient_id = patient_data["patient_id"]
        
        if patient_data["diagnoses"]:
            diag_list = patient_data["diagnoses"][:3]
            diag_text = ", ".join([d["diagnosis"] for d in diag_list])
            summary_parts.append(f"**Primary Diagnoses:** {diag_text} [Source: Diagnoses]")
            for diag in diag_list:
                citations.append({
                    "text": diag["diagnosis"],
                    "source": diag["diagnosis"],
                    "source_file": "Diagnoses",
                    "date": None
                })
        
        if patient_data["vitals"]:
            vitals = patient_data["vitals"][:5]
            latest_vitals = {}
            for vital in vitals:
                vtype = vital["vital_type"]
                if vtype not in latest_vitals:
                    latest_vitals[vtype] = vital
            
            if latest_vitals:
                vitals_summary = "Recent vital signs include: "
                vital_readings = []
                for vtype, reading in latest_vitals.items():
                    vital_readings.append(f"{vtype}: {reading['reading']} ({reading['visit_date']})")
                    citations.append({
                        "text": f"{vtype}: {reading['reading']}",
                        "source": f"{vtype}",
                        "source_file": "Vitals",
                        "date": reading["visit_date"]
                    })
                vitals_summary += ", ".join(vital_readings) + " [Source: Vitals Log]"
                summary_parts.append(vitals_summary)
        
        if patient_data["wounds"]:
            wounds = patient_data["wounds"][:3]
            wound_text = "**Active Wounds:** "
            wound_descriptions = []
            for wound in wounds:
                location = wound["location"]
                description = wound["description"]
                wound_descriptions.append(f"{description} at {location} (onset: {wound['onset_date']}, last visit: {wound['visit_date']})")
                citations.append({
                    "text": f"{description} at {location}",
                    "source": f"{description}",
                    "source_file": "Wounds",
                    "date": wound["visit_date"]
                })
            wound_text += "; ".join(wound_descriptions) + " [Source: Wound Log]"
            summary_parts.append(wound_text)
        
        if patient_data["medications"]:
            meds = patient_data["medications"][:5]
            med_text = "**Current Medications:** "
            med_names = []
            for med in meds:
                med_names.append(f"{med['medication_name']} ({med['frequency']})")
                citations.append({
                    "text": f"{med['medication_name']} ({med['frequency']})",
                    "source": med["medication_name"],
                    "source_file": "Medications",
                    "date": None
                })
            med_text += "; ".join(med_names) + " [Source: Medications]"
            summary_parts.append(med_text)
        
        if patient_data["oasis"]:
            latest_oasis = patient_data["oasis"][0]
            func_text = f"**Functional Status (OASIS - {latest_oasis['assessment_date']}):** "
            func_items = []
            for field in ["ambulation", "transfer", "grooming"]:
                if field in latest_oasis and latest_oasis[field]:
                    desc = str(latest_oasis[field]).split(" - ")[-1][:50]
                    func_items.append(desc)
                    citations.append({
                        "text": desc,
                        "source": field.capitalize(),
                        "source_file": "OASIS",
                        "date": latest_oasis["assessment_date"]
                    })
            if func_items:
                func_text += "; ".join(func_items) + " [Source: OASIS Assessment]"
                summary_parts.append(func_text)
        
        if patient_data["notes"]:
            latest_note = patient_data["notes"][0]
            note_text = f"**Recent Clinical Note ({latest_note['note_date']}):** {latest_note['note_text'][:200]}... [Source: Clinical Notes]"
            summary_parts.append(note_text)
            citations.append({
                "text": latest_note['note_text'][:100],
                "source": latest_note["note_type"],
                "source_file": "Clinical Notes",
                "date": latest_note["note_date"]
            })
        
        summary = "\n\n".join(summary_parts)
        if not summary:
            summary = f"No clinical data available for patient {patient_id}."
        
        return {"summary": summary, "citations": citations}
    
    def _format_patient_context(self, patient_data: Dict[str, Any]) -> str:
        context_parts = []
        
        if patient_data["diagnoses"]:
            context_parts.append("DIAGNOSES:")
            for diag in patient_data["diagnoses"][:5]:
                context_parts.append(f"- {diag['diagnosis']} ({diag['code']})")
        
        if patient_data["medications"]:
            context_parts.append("\nMEDICATIONS:")
            for med in patient_data["medications"][:8]:
                context_parts.append(f"- {med['medication_name']}, {med['frequency']}, Reason: {med['reason']}")
        
        if patient_data["vitals"]:
            context_parts.append("\nVITAL SIGNS (Most Recent):")
            latest_vitals = {}
            for vital in patient_data["vitals"][:10]:
                vtype = vital["vital_type"]
                if vtype not in latest_vitals:
                    latest_vitals[vtype] = vital
            
            for vtype, vital in latest_vitals.items():
                context_parts.append(f"- {vtype}: {vital['reading']} (date: {vital['visit_date']})")
        
        if patient_data["wounds"]:
            context_parts.append("\nWOUNDS:")
            for wound in patient_data["wounds"][:5]:
                context_parts.append(f"- {wound['description']} at {wound['location']} (onset: {wound['onset_date']}, last seen: {wound['visit_date']})")
        
        if patient_data["oasis"]:
            context_parts.append("\nFUNCTIONAL STATUS (OASIS):")
            oasis = patient_data["oasis"][0]
            context_parts.append(f"- Grooming: {oasis['grooming']}")
            context_parts.append(f"- Bathing: {oasis['bathing']}")
            context_parts.append(f"- Transfer: {oasis['transfer']}")
            context_parts.append(f"- Ambulation: {oasis['ambulation']}")
        
        if patient_data["notes"]:
            context_parts.append("\nRECENT CLINICAL NOTES:")
            for note in patient_data["notes"][:3]:
                context_parts.append(f"- [{note['note_date']}] {note['note_type']}: {note['note_text'][:200]}")
        
        return "\n".join(context_parts)
    
    def _create_prompt(self, context: str, patient_data: Dict[str, Any]) -> str:
        prompt = f"""You are a home health clinician writing a concise clinical summary for patient {patient_data['patient_id']}.

Here is the patient's clinical data:

{context}

Please generate a comprehensive clinical summary that:
1. Tells the story of the patient's current clinical condition
2. Focuses on primary diagnoses, recent vital sign trends, active wounds, medication adherence, and functional status
3. Includes specific citations with dates and source files for every claim
4. Is written in clear, professional clinical language
5. Is organized by clinical domains (diagnoses, vitals, wounds, medications, functional status)

Format each statement with the source in brackets, like: "Patient has elevated blood pressure (145/88 on 2026-01-08) [Source: Vitals Log]"

Generate the summary now:"""
        
        return prompt
    
    def _extract_citations(self, summary_text: str, patient_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        citations = []
        pattern = r'\[Source:\s*([^\]]+)\]'
        matches = re.finditer(pattern, summary_text)
        
        for match in matches:
            source_text = match.group(1).strip()
            start_pos = max(0, match.start() - 100)
            context_text = summary_text[start_pos:match.start()].strip()
            text_parts = context_text.split('. ')
            if text_parts:
                citation_text = text_parts[-1]
            else:
                citation_text = context_text[-50:] if len(context_text) > 50 else context_text
            
            citations.append({
                "text": citation_text,
                "source": "Source",
                "source_file": source_text,
                "date": None
            })
        
        return citations
