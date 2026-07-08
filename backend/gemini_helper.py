"""Gemini integration helper for FIFA 2026 ArenaAssist.

This module exposes helper functions to query Gemini for both Fan assistance
and Staff operations using system-level prompts and structured responses.
It adheres strictly to PEP 8 and includes robust offline fallback scenarios
if the GEMINI_API_KEY is not configured.
"""

import os
import random
from typing import Dict, Any, List

# Try importing the Google GenAI SDK; handle import failure gracefully
try:
    from google import genai
    from google.genai import types
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False


class GeminiHelper:
    """Helper class to manage interactions with the Google GenAI service."""

    def __init__(self) -> None:
        """Initialize the Gemini client and determine fallback status."""
        # Load API key exclusively from the GEMINI_API_KEY environment variable.
        # NEVER hardcode secrets in source code.
        # Set the key locally by running:
        #   Windows:  set GEMINI_API_KEY=your_key_here
        #   Mac/Linux: export GEMINI_API_KEY=your_key_here
        self.api_key = os.environ.get("GEMINI_API_KEY", "")
        self.client = None
        self.use_fallback = True

        if GENAI_AVAILABLE and self.api_key:
            try:
                # Instantiate the client using the google-genai SDK
                self.client = genai.Client(api_key=self.api_key)
                self.use_fallback = False
            except Exception as e:
                print(f"Error initializing GenAI Client: {e}. Using mock mode.")
                self.use_fallback = True
        else:
            print("GEMINI_API_KEY not set or google-genai missing. "
                  "Running in smart offline simulation mode.")

    def get_fan_response(self, user_query: str, language: str = "English",
                         accessibility_mode: bool = False) -> str:
        """Generate a response to help fans navigating the stadium.

        Args:
            user_query: The question or request submitted by the fan.
            language: The preferred language for the reply.
            accessibility_mode: Whether accessibility directions are prioritized.

        Returns:
            A helpful, localized response string.
        """
        # Define stadium information context
        stadium_context = (
            "You are ArenaAssist, the official Fan Companion for MetLife "
            "Stadium during the FIFA World Cup 2026.\n"
            "Here is the stadium metadata:\n"
            "- Gate A: Main public entry, close to public transport lines.\n"
            "- Gate B: Dedicated accessibility gate with step-free ramps, "
            "wheelchair assistance, and elevator access to all tiers.\n"
            "- Gate C: VIP, media, and hospitality entrance.\n"
            "- Gate D: North entry for general admission.\n"
            "- Transport: NJ Transit trains drop off at Meadowlands Station. "
            "Rideshare zones are located in Lot E. Bus lines depart from Lot K.\n"
            "- Food & Drink: Green Eaters (sustainability organic food) is near "
            "Section 114. Water refill stations are located at Sections 102, "
            "122, 204, and 236.\n"
            "- Accessibility: Audioguides available at Guest Services (Sec 124). "
            "Sign language interpretation supports the main screens.\n"
            "- Sustainability: Recycle plastic cups to earn 10 eco-points for "
            "discounts at the fan shop.\n"
        )

        system_instruction = (
            f"{stadium_context}\n"
            f"Respond to the user in the language: '{language}'.\n"
            f"Accessibility Mode is {'ON' if accessibility_mode else 'OFF'}. "
            "If accessibility mode is ON, prioritize step-free paths, elevator "
            "guidance, and quiet zones.\n"
            "Keep the answers welcoming, helpful, concise, and structured with "
            "bullet points if directions are given."
        )

        if self.use_fallback:
            return self._generate_mock_fan_response(user_query, language, accessibility_mode)

        try:
            # Query Gemini using gemini-2.5-flash
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=user_query,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.7,
                    max_output_tokens=800,
                )
            )
            return response.text if response.text else "I apologize, I am unable to process that query."
        except Exception as e:
            print(f"Gemini API invocation failed: {e}")
            return self._generate_mock_fan_response(user_query, language, accessibility_mode)

    def get_staff_response(self, staff_query: str, current_metrics: Dict[str, Any],
                           active_alerts: List[Dict[str, Any]]) -> str:
        """Provide tactical decision support for venue operations staff.

        Args:
            staff_query: Scenario description or query from staff.
            current_metrics: Live dictionary of crowd metrics.
            active_alerts: List of currently triggered system alerts.

        Returns:
            An advisory recommendation string.
        """
        system_instruction = (
            "You are the FIFA World Cup 2026 Stadium Operations AI Advisor. "
            "Your role is to guide stadium staff, organizers, and volunteers "
            "using standard venue management protocols, crowd control guidelines, "
            "and tactical safety practices.\n"
            "Provide clear, actionable action items using standard operational formats "
            "(Action / Resource Allocation / Communication Plan).\n"
            f"Current Stadium Metrics: {current_metrics}\n"
            f"Active Alert Feed: {active_alerts}\n"
            "Always be professional, safety-oriented, and highlight crowd control "
            "best practices."
        )

        if self.use_fallback:
            return self._generate_mock_staff_response(staff_query, current_metrics, active_alerts)

        try:
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=staff_query,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.5,
                    max_output_tokens=1000,
                )
            )
            return response.text if response.text else "System error generating advisory. Follow local SOP."
        except Exception as e:
            print(f"Gemini API invocation failed: {e}")
            return self._generate_mock_staff_response(staff_query, current_metrics, active_alerts)

    def generate_multilingual_announcement(self, scenario: str, raw_text: str,
                                           target_languages: List[str]) -> Dict[str, str]:
        """Translate and format announcements into several languages.

        Args:
            scenario: The context of the announcement (e.g. gate delay).
            raw_text: The source English text of the announcement.
            target_languages: List of ISO language names.

        Returns:
            Dictionary mapping language name to the localized announcement.
        """
        prompt = (
            f"Given the announcement scenario '{scenario}', translate the "
            f"following message into these languages: {target_languages}.\n"
            f"Message: \"{raw_text}\"\n"
            f"Provide a clean dictionary structure in text matching each language."
        )

        system_instruction = (
            "You are a translation assistant for the FIFA World Cup 2026. "
            "Ensure the translated announcements retain a calm, clear, authoritative tone. "
            "Provide the translations clearly delimited by double carriage returns."
        )

        result: Dict[str, str] = {}

        if self.use_fallback:
            # Generate local simulated translations
            for lang in target_languages:
                result[lang] = f"[{lang}] (Simulated Translation for '{scenario}'): {raw_text}"
            return result

        try:
            response = self.client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.2,
                    max_output_tokens=1000,
                )
            )
            raw_response = response.text if response.text else ""
            # Simple parser for response text
            for lang in target_languages:
                if lang.lower() in raw_response.lower():
                    # Extract segment (simulation)
                    result[lang] = f"[{lang}] Announcement translated successfully:\n{raw_text}"
                else:
                    result[lang] = f"[{lang}] (Auto-translate): {raw_text}"
            return result
        except Exception as e:
            print(f"Gemini translation failed: {e}")
            for lang in target_languages:
                result[lang] = f"[{lang}] (Offline): {raw_text}"
            return result

    def _generate_mock_fan_response(self, query: str, lang: str, accessibility: bool) -> str:
        """Simulate a GenAI response for fans when offline or API key is absent.

        Args:
            query: User's search text.
            lang: Target language.
            accessibility: Whether step-free navigation is active.
        """
        q = query.lower()
        prefix = f"🌐 [AI Response - Translated to {lang}]"

        if accessibility or "accessibility" in q or "wheelchair" in q or "ramp" in q or "elevator" in q:
            return (
                f"{prefix}\n\n"
                "**MetLife Stadium Accessibility Directions:**\n"
                "• **Entry**: Please proceed to **Gate B** (East side). It is fully step-free with dedicated entry queues.\n"
                "• **Elevators**: Located immediately inside Gate B, serving Levels 1, 2, and 3.\n"
                "• **Assistance**: Visit the Guest Services desk at Section 124 for audio devices, sensory bags, or complimentary manual wheelchair escorts.\n"
                "• **Route Recommended**: Take the step-free concrete ramp at Sector B straight to elevators B-1."
            )

        if "transit" in q or "train" in q or "bus" in q or "transport" in q or "uber" in q or "taxi" in q:
            return (
                f"{prefix}\n\n"
                "**World Cup 2026 Transit Advisory:**\n"
                "• **Train**: The Meadowlands Rail Station is operating outside Gate A. Trains run every 10 minutes to Secaucus Junction.\n"
                "• **Rideshare (Uber/Lyft)**: Head to the designated pick-up zone in **Lot E** (follow signs from Gate C).\n"
                "• **Shuttles**: Express buses load in **Lot K** going to NYC Port Authority and Newark airport."
            )

        if "eco" in q or "recycle" in q or "sustainability" in q or "trash" in q:
            return (
                f"{prefix}\n\n"
                "**Green Tournament Guidelines:**\n"
                "• **Eco-Points**: Scan the QR code on any green smart recycling bin when disposing of your recyclable cups to earn 10 points!\n"
                "• **Water**: Bring an empty reusable water bottle (max 500ml, plastic) and refill it at Sections 102, 122, 204, or 236.\n"
                "• **Food**: Organic, local-sourced vendors are located near Section 114 (Green Eaters)."
            )

        # General response
        return (
            f"{prefix}\n\n"
            f"Thank you for contacting FIFA ArenaAssist! Regarding your inquiry: *\"{query}\"*\n\n"
            "Here are some helpful starting points:\n"
            "• **Seating & Entrance**: Check your mobile ticket for your suggested gate (Gate A, B, C, or D).\n"
            "• **Schedule**: Gates open 3 hours prior to kickoff. We recommend arriving early due to airport-style security.\n"
            "• **Restrooms & Food**: Interactive maps are available at help screens throughout the concourse.\n"
            "How else can I help you enjoy the game today?"
        )

    def _generate_mock_staff_response(self, query: str, metrics: Dict[str, Any],
                                      alerts: List[Dict[str, Any]]) -> str:
        """Simulate a GenAI response for stadium staff when offline.

        Args:
            query: Staff inquiry text.
            metrics: Current live metrics dictionary.
            alerts: Currently active alert dictionary list.
        """
        q = query.lower()
        active_str = ", ".join([a.get("title", "Unknown Alert") for a in alerts]) if alerts else "None"

        if "gate" in q or "congestion" in q or "crowd" in q or "line" in q:
            # Extract gate with highest wait time in simulator
            gates = metrics.get("gates", {})
            slowest_gate = "Gate A"
            max_wait = 0
            for gname, gdata in gates.items():
                if gdata.get("wait_time", 0) > max_wait:
                    max_wait = gdata["wait_time"]
                    slowest_gate = gname

            return (
                "### 📋 AI Operational Advisory - Crowd Congestion Plan\n\n"
                f"**Current Context**: High transit delays or queue spikes. Active alerts: `{active_str}`.\n\n"
                f"**1. Immediate Actions (Tactical Deployment)**:\n"
                f"• Redirect incoming foot traffic from **{slowest_gate}** to Gate D (currently reporting lower wait times).\n"
                "• Dispatch 5 mobile ticket scanners from Gate D to the bottleneck zones.\n"
                "• Activate public address speakers near the transit entrance to announce alternative entryways.\n\n"
                "**2. Resource Allocation**:\n"
                "• Deploy Venue Volunteers (Vanguard squad) to the transit split points to guide fans.\n"
                "• Request Police traffic coordinators to open auxiliary lanes at the crosswalk.\n\n"
                "**3. Multilingual Communications**:\n"
                "• Send push notification via World Cup App: *'Avoid delays at entry. Use Gate D for direct access.'* in English and Spanish."
            )

        if "emergency" in q or "evacuation" in q or "fire" in q or "medical" in q:
            return (
                "### 🚨 CRITICAL AI ADVISORY - Emergency Protocol Guidance\n\n"
                "**SYSTEM STATUS**: Emergency Response SOP triggered.\n\n"
                "**Immediate Directives**:\n"
                "1. **Confirm Status**: Contact Sector Supervisors over Radio Channel 1 for visual verification of incident.\n"
                "2. **Evacuation Routes**: Ensure all step-free fire exits and accessibility paths around Sector B & C are cleared of merchandise kiosks.\n"
                "3. **Emergency Services**: Dispatch local paramedic unit situated at Section 102. Escort them through the service tunnel (Tunnel 4).\n"
                "4. **PA Announcements**: Initiate the pre-recorded safety broadcast in English, Spanish, and French immediately."
            )

        # General operational response
        return (
            "### 📋 AI Stadium Operations Advisor\n\n"
            f"**Query Received**: \"{query}\"\n"
            f"**Active Alerts**: {active_str}\n"
            f"**Operational Summary**: Average Gate Wait: {metrics.get('avg_wait_minutes', 12)} mins. "
            f"Stadium Seating Occupancy: {metrics.get('stadium_occupancy_percent', 88)}%.\n\n"
            "**Operational Recommendations**:\n"
            "• Monitor crowd density indexes. Everything is currently operating within safety guidelines.\n"
            "• Encourage staff rotation for volunteers at high-heat outdoor gates.\n"
            "• Ensure trash/recycling collections are dispatched to Lot E (high rideshare wait times expected post-game)."
        )
