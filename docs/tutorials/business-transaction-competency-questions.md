---
title: ISO 20022 Business Transaction Competency Questions
description: Exploration of the ISO 20022 Business Process Catalogue using the Ecore model and Model Context Protocol (MCP).
tags:
  - ISO 20022
  - Ecore
  - MCP
  - Competency Questions
  - Business Process Catalogue
  - Semantic Interoperability
  - Model Quality
---

# ISO 20022 Business Transaction Competency Questions

| Metadata | Value |
| --- | --- |
| Version | 1.0.0 |
| Status | Draft |
| Date | 2026-12-04 |
| Domain | ISO 20022 |
| Model | ISO 20022 Ecore |
| Interface | Model Context Protocol (MCP) |
| Scope | Business Process Catalogue |

## Introduction

This document captures a series of competency questions developed
through the interrogation of the ISO 20022 Ecore model using a
Model Context Protocol (MCP) interface.

The questions progressively explore the ISO 20022 Business
Process Catalogue, its semantic relationships, visualisation
capabilities, structural completeness and model integrity.

They demonstrate the potential for machine-actionable exploration,
documentation generation and quality assessment of the ISO 20022
Repository.

!!! note "BusinessActivity is a conceptual term"

    The ISO 20022 Ecore metamodel loaded by this server does not declare a
    `BusinessActivity` class. Its `BusinessProcess` documentation describes
    business activities, but an activity must not be treated as a separate
    model object without a corresponding class or explicit relationship.
    Inspect `ecore://schema` before mapping these questions to tool calls.

## 1. Business Model Discovery

The initial questions focus on discovering model elements,
navigating their relationships and establishing traceability
between Business Processes, Business Transactions, Business
Roles and Messages.

| ID | Competency Question | Objective |
| --- | --- | --- |
| ISO20022-CQ-001 | Find one Business Process with linked Business Transactions. | Discover transaction relationships. |
| ISO20022-CQ-002 | Find the Business Roles associated with those transactions. | Identify role participation. |
| ISO20022-CQ-003 | Find the messages used in the FinancialInstitutionCreditTransfer transactions. | Establish transaction-to-message traceability. |
| ISO20022-CQ-004 | Find all information about *E-invoice operator issues the correction Invoice Tax Report*. | Perform detailed model element interrogation. |
| ISO20022-CQ-005 | Produce a table of Business Processes and their transactions. | Establish process-to-transaction relationships. |

### Expected Capabilities

- Model element discovery.
- Metaclass-based interrogation.
- Relationship traversal.
- Semantic metadata retrieval.
- Transaction-to-message traceability.
- Structured documentation generation.

## 2. Account Opening Analysis

Account Opening provides a focused use case for exploring
the structural and behavioural relationships within the
ISO 20022 Business Process Catalogue.

| ID | Competency Question | Objective |
| --- | --- | --- |
| ISO20022-CQ-006 | Show the transactions for AccountOpening. | Discover constituent transactions. |
| ISO20022-CQ-007 | Show the associated Business Roles. | Establish role responsibilities. |
| ISO20022-CQ-008 | Produce a Business Process diagram. | Visualise process structure. |
| ISO20022-CQ-009 | Produce a Business Transaction diagram. | Visualise transaction interactions. |
| ISO20022-CQ-010 | Produce an activity diagram with transactions and their participants. | Visualise behavioural relationships. |
| ISO20022-CQ-011 | Produce a table describing activities and their initiators. | Establish activity ownership and initiation. |
| ISO20022-CQ-012 | Show the Business Areas and Business Processes containing AccountOpening transactions. | Establish hierarchical traceability. |

### Expected Capabilities

- Business Process discovery.
- Business Transaction decomposition.
- Business Role identification.
- Participant identification.
- Activity identification.
- Activity initiation identification.
- Hierarchical navigation.
- Reverse relationship traversal.
- Automated diagram generation.

### Expected Documentation Outputs

The interrogation should enable the generation of:

- Business Process diagrams.
- Business Transaction diagrams.
- Activity diagrams.
- Participant interaction diagrams.
- Activity and initiator tables.
- Business Area and Business Process traceability tables.

## 3. Business Model Visualisation

These competency questions explore the ability to dynamically
generate graphical representations directly from the ISO 20022
model rather than relying exclusively on manually maintained
documentation.

| ID | Competency Question | Objective |
| --- | --- | --- |
| ISO20022-CQ-013 | Can we generate activity diagrams with transactions and participants? | Derive behavioural representations from the model. |
| ISO20022-CQ-014 | Can we reproduce the supplied activity diagram format? | Reconstruct ISO 20022 documentation artefacts. |
| ISO20022-CQ-015 | Can we produce an equivalent diagram for Investment Funds? | Demonstrate repeatability across Business Areas. |

### Expected Visualisation Capabilities

| Visualisation | Purpose |
| --- | --- |
| Business Area diagram | Illustrate the organisation of Business Processes within a Business Area. |
| Business Process diagram | Illustrate the structure of a Business Process. |
| Business Transaction diagram | Illustrate transactions and their relationships. |
| Activity diagram | Illustrate activities, behavioural flows and responsibilities. |
| Swimlane diagram | Illustrate activities associated with Business Roles or Participants. |
| Sequence diagram | Illustrate interactions and message exchanges where ordering is available. |
| Relationship graph | Illustrate associations between model elements. |
| Dependency graph | Illustrate model element dependencies. |

!!! tip "Model-driven documentation"

    Generating documentation directly from the authoritative
    model can reduce the duplication of information, improve
    consistency and reduce the maintenance overhead associated
    with manually maintained diagrams and documentation.

!!! note "Behavioural information"

    Activity ordering, message sequencing and control flow
    must be supported by explicit model information.

    The absence of such information must not result in
    the invention of behavioural relationships.

## 4. Model Integrity and Completeness

These questions investigate the structural integrity,
connectivity and completeness of the ISO 20022 Repository.

| ID | Competency Question | Objective |
| --- | --- | --- |
| ISO20022-CQ-016 | Show transactions that have no associated Business Roles or participants. | Identify potentially incomplete transaction definitions. |
| ISO20022-CQ-017 | Are there any participants or actors with no relationships? | Detect potentially orphaned model elements. |
| ISO20022-CQ-018 | Which Business Areas have no Business Processes? | Identify potential structural completeness gaps. |

### Model Quality Dimensions

| Quality Dimension | Description |
| --- | --- |
| Completeness | Determines whether expected model elements and relationships are present. |
| Connectivity | Determines whether model elements are appropriately connected to the wider model. |
| Consistency | Determines whether model relationships are internally consistent. |
| Conformance | Determines whether model instances comply with their metamodel constraints. |
| Traceability | Determines whether relationships between model elements can be established. |
| Referential Integrity | Determines whether references resolve to valid model elements. |
| Semantic Integrity | Determines whether model relationships are meaningful and appropriate. |

### Potential Quality Findings

| Finding | Description |
| --- | --- |
| Orphaned Business Transaction | A Business Transaction without an expected relationship to a Business Process. |
| Unassociated Business Role | A Business Role without expected participation relationships. |
| Orphaned Participant | A Participant without relevant model relationships. |
| Empty Business Area | A Business Area without associated Business Processes. |
| Incomplete Business Transaction | A Business Transaction missing expected roles, participants or interactions. |
| Unresolved Reference | A reference that cannot be resolved to its target model element. |
| Incomplete Traceability | An expected relationship path that cannot be established. |

!!! warning "Quality findings versus conformance violations"

    The absence of a relationship does not necessarily
    constitute a metamodel conformance violation.

    Each finding must be evaluated against:

    - Ecore reference cardinalities.
    - Containment semantics.
    - Explicit model constraints.
    - Applicable ISO 20022 business rules.
    - Registration and lifecycle status.
    - Repository scope and completeness.

    Findings should therefore be classified as confirmed
    violations, potential quality issues or permitted
    model states.

## 5. Conceptual Coverage

Collectively, the competency questions interrogate a range
of structural, semantic and behavioural relationships within
the ISO 20022 model.

### 5.1 Conceptual Relationship Diagram

```mermaid
flowchart TD
    BA["Business Area"]
    BP["Business Process"]
    BT["Business Transaction"]
    BR["Business Role"]
    ACT["Activity"]
    PA["Participant / Actor"]
    MF["Message / Message Flow"]
    MD["Message Definition"]

    BA --> BP
    BP --> BT
    BT --> BR
    BT --> ACT
    BR --> PA
    ACT --> MF
    MF --> MD

    classDef structural fill:#1e3a5f,color:#fff,stroke:#14283f
    classDef behavioural fill:#176b68,color:#fff,stroke:#104b49
    classDef messaging fill:#6b4c8a,color:#fff,stroke:#49345f

    class BA,BP,BT structural
    class BR,ACT,PA behavioural
    class MF,MD messaging
```

!!! note "Conceptual representation"

    This diagram illustrates the conceptual scope of the
    competency questions.

    It is not a normative representation of the ISO 20022
    metamodel and does not assert specific Ecore EReferences,
    containment relationships, navigability or cardinalities.

    These relationships must be verified against the
    authoritative Ecore metamodel and repository resource.

### 5.2 Conceptual Relationship Coverage

| Source Concept | Target Concept | Interrogation Purpose |
| --- | --- | --- |
| Business Area | Business Process | Discover Business Processes associated with a Business Area. |
| Business Process | Business Transaction | Discover transactions associated with a process. |
| Business Transaction | Business Role | Identify roles involved in a transaction. |
| Business Transaction | Activity | Discover activities associated with a transaction. |
| Business Role | Participant | Explore role and participant relationships. |
| Activity | Message Flow | Explore information exchanges associated with activities. |
| Message Flow | Message Definition | Establish traceability to Message Definitions. |

### 5.3 Interrogation Dimensions

```mermaid
flowchart LR
    CQ["Competency Questions"]

    CQ --> S["Structural"]
    CQ --> SE["Semantic"]
    CQ --> B["Behavioural"]
    CQ --> Q["Quality"]
    CQ --> D["Documentation"]

    S --> S1["Hierarchy"]
    S --> S2["Containment"]

    SE --> SE1["Definitions"]
    SE --> SE2["Relationships"]

    B --> B1["Activities"]
    B --> B2["Interactions"]

    Q --> Q1["Completeness"]
    Q --> Q2["Connectivity"]

    D --> D1["Tables"]
    D --> D2["Diagrams"]
```

## 6. ISO 20022 MCP Capability Assessment

The competency questions can be generalised into eight
capability categories for assessing the ISO 20022 Ecore
MCP implementation.

### 6.1 Capability Categories

| ID | Capability | Purpose |
| --- | --- | --- |
| CAP-001 | Entity Discovery | Find model elements by name, type or identifier. |
| CAP-002 | Relationship Traversal | Navigate between related model elements. |
| CAP-003 | Hierarchical Navigation | Traverse Business Areas, Business Processes and Business Transactions. |
| CAP-004 | Reverse Relationship Traversal | Determine where model elements are referenced or used. |
| CAP-005 | Semantic Interrogation | Retrieve definitions, attributes and associated metadata. |
| CAP-006 | Dynamic Documentation | Generate tables and documentation directly from the model. |
| CAP-007 | Dynamic Visualisation | Generate process, transaction and activity diagrams. |
| CAP-008 | Model Integrity Assessment | Identify missing relationships, orphaned elements and potentially incomplete definitions. |

### 6.2 Competency Question to Capability Mapping

| Capability | Associated Competency Questions |
| --- | --- |
| CAP-001 | CQ-001, CQ-004, CQ-006 |
| CAP-002 | CQ-002, CQ-003, CQ-005, CQ-007, CQ-010 |
| CAP-003 | CQ-005, CQ-006, CQ-012, CQ-018 |
| CAP-004 | CQ-012, CQ-017 |
| CAP-005 | CQ-004, CQ-011 |
| CAP-006 | CQ-005, CQ-011, CQ-012 |
| CAP-007 | CQ-008, CQ-009, CQ-010, CQ-013, CQ-014, CQ-015 |
| CAP-008 | CQ-016, CQ-017, CQ-018 |

### 6.3 Model-Driven Capability Architecture

```mermaid
flowchart TD
    U["User / Agent"]
    CQ["Natural Language Competency Question"]
    MCP["ISO 20022 MCP Interface"]
    ECORE["ISO 20022 Ecore Metamodel"]
    RES["ISO 20022 Repository Resource"]

    U --> CQ
    CQ --> MCP

    MCP -->|"Metamodel interrogation"| ECORE
    MCP -->|"Model interrogation"| RES
    RES -->|"Conforms to"| ECORE

    MCP --> ED["Entity Discovery"]
    MCP --> RT["Relationship Traversal"]
    MCP --> MI["Model Integrity Assessment"]
    MCP --> SI["Semantic Interrogation"]

    ED --> OUT["Structured Results"]
    RT --> OUT
    MI --> OUT
    SI --> OUT

    OUT --> T["Tables"]
    OUT --> V["Visualisations"]
    OUT --> D["Documentation"]
    OUT --> QR["Quality Reports"]

    classDef source fill:#1e3a5f,color:#fff,stroke:#14283f
    classDef interface fill:#176b68,color:#fff,stroke:#104b49
    classDef output fill:#6b4c8a,color:#fff,stroke:#49345f

    class ECORE,RES source
    class MCP interface
    class T,V,D,QR output
```

### 6.4 Capability Assessment Criteria

| Criterion | Description |
| --- | --- |
| Correctness | Returned information accurately represents the underlying model. |
| Completeness | All relevant model elements and relationships within the declared scope are returned. |
| Traceability | Results can be traced to authoritative model elements. |
| Reproducibility | Equivalent interrogations against the same model version produce semantically equivalent results. |
| Semantic Fidelity | The meaning and constraints of the authoritative model are preserved. |
| Explainability | The relationships and reasoning supporting results can be explained. |
| Performance | Interrogations complete within acceptable operational limits. |
| Machine Actionability | Results can be consumed programmatically by downstream services and agents. |

!!! info "Separation of concerns"

    The assessment should distinguish between:

    1. The quality of the ISO 20022 metamodel.
    2. The quality of the ISO 20022 Repository resource.
    3. The correctness of the MCP implementation.
    4. The correctness of generated interpretations.
    5. The fidelity of generated documentation and visualisations.

    A failure in one layer must not automatically be
    attributed to another layer.

## 7. Reusable Competency Question Library

The initial competency questions provide the foundation
for a reusable library of generic competency question
patterns applicable across the ISO 20022 Ecore model.

These patterns can support model exploration, automated
testing, semantic interrogation and repository quality
assessment.

### 7.1 Generic Competency Question Patterns

| Pattern ID | Category | Generic Competency Question |
| --- | --- | --- |
| CQP-001 | Discovery | Which instances of a given metaclass exist? |
| CQP-002 | Association | Which model elements are related to a given element? |
| CQP-003 | Containment | Which elements contain a given element? |
| CQP-004 | Dependency | Which elements depend upon a given element? |
| CQP-005 | Usage | Where is a particular model element used? |
| CQP-006 | Behaviour | How do participants interact within a Business Transaction? |
| CQP-007 | Completeness | Which elements have missing expected relationships? |
| CQP-008 | Connectivity | Which elements are disconnected from the wider model? |
| CQP-009 | Documentation | Can documentation be generated directly from the model? |
| CQP-010 | Visualisation | Can graphical representations be derived from model relationships? |

### 7.2 Parameterised Question Templates

| Pattern ID | Question Template | Parameters |
| --- | --- | --- |
| CQP-001 | Find all instances of `{metaclass}`. | Metaclass |
| CQP-002 | Find all `{targetMetaclass}` elements associated with `{sourceElement}`. | Source element, target metaclass |
| CQP-003 | Find all elements containing `{targetElement}`. | Target element |
| CQP-004 | Find all elements that depend upon `{targetElement}`. | Target element |
| CQP-005 | Show where `{targetElement}` is used. | Target element |
| CQP-006 | Show how participants interact within `{businessTransaction}`. | Business Transaction |
| CQP-007 | Find instances of `{metaclass}` missing `{expectedReference}`. | Metaclass, expected reference |
| CQP-008 | Find instances of `{metaclass}` without qualifying relationships. | Metaclass, relationship scope |
| CQP-009 | Generate `{documentType}` for `{modelElement}`. | Document type, model element |
| CQP-010 | Generate `{diagramType}` for `{modelElement}`. | Diagram type, model element |

### 7.3 Competency Question Metadata

Each competency question should be maintained as a governed,
identifiable and version-controlled asset.

| Metadata Element | Description |
| --- | --- |
| Identifier | Persistent identifier for the competency question. |
| Title | Human-readable title. |
| Description | Description of the question and its purpose. |
| Category | Classification of the competency question. |
| Pattern | Associated reusable question pattern. |
| Parameters | Input parameters required to execute the question. |
| Source Metaclass | Primary Ecore EClass being interrogated. |
| Target Metaclass | Target Ecore EClass, where applicable. |
| References | EReferences used during interrogation. |
| Attributes | EAttributes used during interrogation. |
| Preconditions | Conditions required before execution. |
| Expected Result | Expected result structure or semantic conditions. |
| Acceptance Criteria | Criteria used to determine successful execution. |
| Model Version | Version of the ISO 20022 model under interrogation. |
| MCP Version | Version of the MCP implementation. |
| Provenance | Source and history of the competency question. |
| Status | Lifecycle or approval status. |
| Version | Semantic version of the competency question. |

### 7.4 Competency Question Lifecycle

```mermaid
flowchart TD
    D["Define Competency Question"]
    C["Classify Question"]
    M["Map to Ecore Metamodel"]
    P["Define Parameters"]
    E["Define Expected Results"]
    X["Execute through MCP"]
    V{"Acceptance Criteria Met?"}
    A["Accept Result"]
    F["Investigate Failure"]
    R["Record Evidence"]
    G["Register Regression Test"]

    D --> C
    C --> M
    M --> P
    P --> E
    E --> X
    X --> V

    V -->|Yes| A
    V -->|No| F

    F --> X
    A --> R
    R --> G
```

### 7.5 Potential Applications

The competency question library can provide the basis for:

- Automated MCP regression testing.
- ISO 20022 Repository quality assurance.
- Ecore metamodel conformance assessment.
- Semantic model completeness assessment.
- Automated Business Process Catalogue documentation.
- Machine-actionable ISO 20022 model exploration.
- Model-driven graphical visualisation.
- Repository release comparison.
- Model change impact assessment.
- Semantic interoperability assessment.
- AI agent capability assessment.
- Evidence supporting the adoption of Ecore within
  ISO 20022 Part 1.

### 7.6 Competency Questions as Governed Assets

!!! abstract "From exploratory questions to governed competency questions"

    Competency questions should be treated as reusable
    information assets rather than disposable natural
    language prompts.

    By assigning persistent identifiers, documenting
    expected outcomes and maintaining traceability to
    the authoritative metamodel, competency questions
    can become executable semantic contracts between
    the ISO 20022 model, its MCP interface and its
    consumers.

    This enables a repeatable, evidence-driven approach
    to assessing model quality, semantic fidelity and
    machine-actionable interoperability.
