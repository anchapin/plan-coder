<think>
We need produce ~2 pages methodology only, markdown headings. Need exclude results/empirical evaluations. Need intuitive technical blog. We should not mention findings/results. Could mention iterative fault correction as methodology? It's RtD phase, but arguably based on deployment. Focus methodology. Explain framework, prototype mechanics, RtD, evaluation framework perhaps methodology but avoid empirical evaluation. Approximately 1000-1300 words maybe 2 pages. Need make accessible. Don't include experiments/results. Since paper has future conference 2026, just blog. Ensure no results statements. Title maybe. Need clarify messages, registration, dual view, logging, methodological protocol. Include evaluation dimensions and descriptive triangulation but that's methodology, no outcomes. Mention session structure and participant procedure without empirical results. Exclude results like playfulness ratings, clustering. We can state how study will assess. Since paper's study completed, but blog methodology. Could frame "The project follows..." and "The evaluation approach..." no results.

Need perhaps no citations? Could cite concepts lightly. Approximately 2 pages. Let's draft 1200 words. Method only. Main ideas include Immersive Commons framework. User asks convert research paper, focus methodology. Include technical stack Unity 6 URP, Quest 3, Photon Fusion 2 Shared Mode. Explain discover dialogue. Calibration. Logging limitations maybe methodology not results. Need avoid saying interruption prevented continuous trajectory analysis? That's methodological limitation rather than empirical evaluation. Include data handling: participant ID, wear windows, venue coordinates, event positions, questionnaires and open text. Participant demographics? Probably not needed; methodology perhaps mention 15 participants, two sessions, two headsets rotated, public display. But requirement exclude experiments/results; participants/site/procedure is methodology. We can include details but no empirical findings. Two pages.

Let's write polished markdown.
</think>
# Immersive Commons: Designing Spatial Dialogue for Co-Located Mixed Reality

Head-mounted mixed reality usually treats each headset as a private window. That creates an interesting tension in shared spaces: the technology may make the physical environment more immersive, but it can also make people who are not wearing a headset harder to notice—or even harder for headset users themselves to perceive.

**Immersive Commons** is a design framework that asks a different question:

> How can mixed reality support conversation between people sharing the same room?

To explore the answer, the researchers built **Atmos Messages**, a prototype for creating and discovering temporary messages anchored in physical space. The system combines embodied gestures, networked headsets, expiring digital objects, and a public floor-plan display.

This post focuses on the methodology: how the framework is structured, how the prototype works, and how the researchers evaluate the system.

---

## From Private Immersion to a Spatial Commons

The project is grounded in three ideas.

First, communication should be **embodied**. Instead of opening a conventional panel or scrolling through a menu, users perform a physical gesture in the room. The action of creating a message becomes visible to nearby participants.

Second, messages should be **temporally bounded**. They appear, invite attention, and eventually disappear. This “ephemerality” makes the interaction feel lighter and less permanent than conventional posts or documents.

Third, the room itself should act as a **communicative medium**. A message placed beneath a model, beside a doorway, or near a table is interpreted through its architectural context. Its meaning comes not only from its text but also from where it appears.

Together, these ideas shift MR from isolated content consumption toward a shared spatial practice—a commons in which people encounter, contribute to, and respond through the same environment.

---

## A Research Through Design Methodology

The work follows **Research Through Design**, or RtD. Rather than beginning with a fixed hypothesis and building a tool to test it, the researchers use a functioning artefact as the primary research instrument.

The methodology has three overlapping phases:

1. **Interaction prototyping**  
   The team tests whether message creation can be expressed as a visible bodily action.

2. **System integration**  
   Networking, spatial registration, message expiration, and event logging are added so that the artefact can operate as a shared system.

3. **Situated deployment**  
   The prototype is used in a real interior with co-located participants and a public display.

Each phase produces both a revised artefact and a new design question. The sessions are therefore treated as an **iteration pair**, not identical replications: technical problems discovered during deployment feed back into the next version of the system.

This makes implementation part of the inquiry. Spatial calibration, reconnection behaviour, and network permissions are not treated as hidden engineering details; they are understood as conditions that shape whether spatial dialogue can work at all.

---

## The Core Interaction: Message Planets

Atmos Messages represents each contribution as a small, semi-transparent sphere called a **Message Planet**.

### Creating a message

The primary interaction is a continuous three-part gesture:

1. **Pinch** to grasp a new point in space.
2. **Pull** it outward.
3. **Release** to anchor the resulting planet.

The gesture can be performed with bare-hand tracking or a controller. Technically, pinch detection uses hysteresis so that small tracking fluctuations do not accidentally trigger the interaction, while a grace period helps preserve the gesture through temporary tracking loss.

When released, the planet remains at the location of the release point. The result resembles pulling an object into existence rather than opening a software interface.

### Composing its content

Each planet carries text that other participants can encounter. There are two authoring routes:

- **Voice transcription:** Speech is recorded, converted by a cloud speech-to-text service, and displayed with the planet.
- **Preset messages:** A set of predefined texts provides a fallback when speech recognition is unavailable or a faster interaction is preferred.

Eight visual planet types are available through a world-space selection ring.

### Discovering and responding

A message is designed to become the beginning of another interaction. Any participant can re-grab an existing planet, transfer interaction authority to themselves, and continue the exchange without resetting its remaining lifetime.

This creates a loop the authors call **Discover-and-Dialogue**:

- A participant encounters a message.
- They read or listen to it.
- They may add, replace, or otherwise transform its content.
- The new communicative act remains in the shared space.

The prototype deliberately separates authoring from reading. Someone can contribute very little while becoming an active participant by discovering and responding to other people’s messages.

---

## Making Messages Disappear

Every planet has a selectable lifespan of between ten minutes and two hours. A rotary dial allows the participant to choose the duration while previewing the effect.

The planet’s initial size reflects the selected lifetime through a non-linear mapping, while gradual shrinking signals that it is approaching expiration.

This is more than a cleanup mechanism. Expiration makes time visible and turns disappearance into part of the message’s meaning. A temporary trace may encourage a person to read it now, or make creating one feel less consequential than publishing permanent content.

The countdown also continues when a planet is re-grabbed. Moving or responding to a message does not grant it a new lifetime, so the original temporal boundary remains intact.

---

## Synchronising the Same Physical Room

The central technical challenge is ensuring that a planet anchored to one physical point appears at that same point for every participant.

At the beginning of a session, the hosting headset creates a **shared spatial anchor** at a fixed, physically marked location in the venue. This anchor is persisted and re-localised on later launches, allowing the system to survive headset hand-offs and restarts.

Guest headsets automatically discover the co-located session after a one-time device permission. A reconnection watchdog rejoins the shared session following brief network interruptions.

If co-location registration is unavailable, the application can still run in a device-local coordinate frame. However, the system then lacks a common physical frame of reference. The design therefore treats spatial registration as necessary social infrastructure rather than an optional enhancement.

### Two-point calibration

At the start of each session, participants place two short-lived calibration planets:

- One at the venue’s marked origin.
- One at a surveyed corner.

These provide known correspondences between virtual space and the building. From them, the system solves for the floor plan’s:

- Origin
- Rotation
- Scale

The calibration process converts approximate spatial tracking into a stable mapping between virtual objects and architectural coordinates.

---

## Supporting Both Headset Users and Observers

Atmos Messages uses two complementary views.

### First-person view

Headset users experience the messages directly within passthrough MR. They can move through the room, approach planets, read their contents, and create or modify messages through bodily gestures.

### Public third-person view

A public display presents a top-down overview of the room. It shows:

- Coloured markers for message planets.
- Live head markers for participants.
- The calibrated floor plan of the venue.

This view avoids the shifting perspective of an individual headset. Instead, it gives observers a scene-level representation of where people are and how messages are distributed through the architectural space.

The dual-view architecture therefore supports asymmetric participation. People without headsets can follow the shared activity without needing to see through another participant’s eyes, while headset users still receive a private, embodied interaction.

---

## Evaluation Framework

The researchers evaluate the system through three dimensions.

### 1. Social legibility

This asks whether communicative acts and contributions can be understood by others. It includes both the visibility of an action and questions of authorship—for example, whether participants can tell that one person created a message rather than another.

### 2. Co-located awareness

This concerns whether participants perceive others’ presence and activity and understand the messages as contributions from people currently sharing the room.

### 3. Spatial engagement

This examines how participants use and interpret the architectural setting, including where messages are placed and how their placement relates to the room’s physical features.

These dimensions are assessed by triangulating several kinds of evidence:

- Likert-scale questionnaire responses
- Open-ended written accounts
- Observations of interaction
- Timestamped event records
- Floor-plan maps of message placement
- Spatial-density maps of interaction

Participant identifiers link questionnaires to behavioural records. Facilitator logs identify when each headset was worn, providing a wear window for interpreting the data.

The system logs the creation, anchoring, release, and re-grabbing of planets, along with spatial-alignment events. Head-pose data is also collected when possible. Because complete trajectory tracking cannot be assumed in a networked deployment, the primary spatial analysis relies on discrete interaction events with valid venue coordinates rather than reconstructing every movement between them.

---

## Deployment Setup

The prototype is deployed in a mixed-use academic interior containing studio, exhibition, and circulation zones. The venue is approximately 20 by 18 metres and includes architectural features that provide meaningful placement options.

Fifteen participants take part across two afternoon sessions, two days apart. Two co-located headsets are used in rotation, while the public overview display operates continuously.

Before each session, the team:

1. Establishes the shared anchor at the marked origin.
2. Confirms co-location permissions on each device.
3. Performs the two-point venue calibration.
4. Verifies network connectivity and shared-session membership.
5. Opens the wear-window log.

This procedure makes the requirements of shared-space MR explicit. A spatially aligned virtual message has much less value if participants cannot agree on where it belongs or cannot reach it reliably.

---

## Building a Framework for More Social MR

Atmos Messages is ultimately presented as a working example of the broader **Immersive Commons** framework. Its methodology suggests that socially meaningful co-located MR depends on more than synchronising virtual objects.

A convincing spatial-dialogue system must coordinate:

- A visible, embodied way to create contributions.
- A shared physical frame of reference.
- Temporal rules that make messages temporary and approachable.
- A distinction between headset users and public observers.
- Clear infrastructure for calibration, permissions, networking, and recovery.
- An evaluation approach that treats legibility, awareness, and architectural use as connected concerns.

The central methodological move is to design the system around **shared place**. Messages are not simply files exchanged between devices; they are temporary traces positioned within an inhabited interior. Their technical coordinates, visible form, lifetime, and relationship to surrounding architecture all shape how people participate in the exchange.