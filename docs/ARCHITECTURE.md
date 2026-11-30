# Architecture and design (Mermaid diagrams)

Render with any Mermaid viewer (GitHub, VS Code extension, mermaid.live) and export images for the project report.

## 1. System architecture
```mermaid
flowchart LR
  U[Browser] -->|HTTPS JSON| R[React + Vite SPA]
  R -->|Token auth, axios| D[Django REST API]
  D --> P[(PostgreSQL)]
  D --> M[(media/ images)]
  D --> CV[OpenCV: colours, features, k-NN]
  D -.optional.-> L[LLM provider API]
```
Request flow: React calls the API, Django validates and authenticates, reads/writes PostgreSQL, calls OpenCV or (optionally) an LLM, and returns structured JSON. API keys never reach the browser.

## 2. Entity-relationship diagram
```mermaid
erDiagram
  USER ||--o| USERPROFILE : has
  USERPROFILE }o--o{ CATEGORY : prefers
  CATEGORY ||--o{ ARTWORK : contains
  ARTIST ||--o{ ARTWORK : paints
  ARTWORK }o--o{ TAG : tagged
  USER ||--o{ FAVOURITE : saves
  ARTWORK ||--o{ FAVOURITE : saved_as
  USER ||--o{ VIEWINGHISTORY : views
  ARTWORK ||--o{ VIEWINGHISTORY : viewed_as
  USER |o--o{ USERACTIVITY : generates
  ARTWORK |o--o{ USERACTIVITY : about
  ARTWORK ||--o| ARTWORKFEATURE : has
  USER |o--o{ ARTWORKANALYSIS : uploads
  CATEGORY |o--o{ ARTWORKANALYSIS : detected_as
  USER ||--o{ CHATCONVERSATION : owns
  CHATCONVERSATION ||--o{ CHATMESSAGE : contains
  ARTWORK {
    string title
    string style
    string surface
    string medium
    string color_family
    json dominant_colors
    text ai_summary
    int view_count
  }
```

## 3. Data flow diagrams
Level 0
```mermaid
flowchart LR
  V[Visitor / User] -->|search, browse, upload, chat, login| S((ArtMind system))
  S -->|artworks, recommendations, analysis, answers| V
  S <-->|read / write| DB[(Database)]
  S -.optional prompts.-> LLM[LLM provider]
  A[Admin] -->|manage catalogue| S
```
Level 1
```mermaid
flowchart TB
  U[User] --> P1[1 Authenticate]
  U --> P2[2 Browse and filter gallery]
  U --> P3[3 Natural-language search]
  U --> P4[4 Assistant chat]
  U --> P5[5 Image recognition]
  U --> P6[6 Favourites and history]
  P1 <--> D1[(Users, profiles)]
  P2 <--> D2[(Artworks, categories, tags)]
  P3 --> D2
  P4 --> D2
  P4 <--> D3[(Conversations)]
  P5 <--> D4[(Analyses, features)]
  P5 --> D2
  P6 <--> D5[(Favourites, history, activity)]
  P7[7 Recommendations] --> D2
  P7 --> D5
  P8[8 Analytics] --> D5
  U --> P7
  U --> P8
```

## 4. Use cases
```mermaid
flowchart LR
  G([Guest]) --- U1[Browse and filter paintings]
  G --- U2[Search in natural language]
  G --- U3[View details, download PDF/Word]
  G --- U4[Ask the assistant]
  G --- U5[Upload painting for analysis]
  G --- U6[View style insights]
  M([Member]) --- U1
  M --- U7[Register / sign in]
  M --- U8[Save favourites]
  M --- U9[Personal dashboard and recommendations]
  M --- U10[Edit preferences, keep chat history]
  AD([Admin]) --- U11[Manage artworks, artists, categories, users]
```

## 5. Activity flowcharts
Image recognition
```mermaid
flowchart TD
  A[Choose image] --> B{Type JPG/PNG/WEBP and under 10 MB?}
  B -- no --> E[Show error]
  B -- yes --> C[Upload to API]
  C --> D{Valid, decodable, at least 64 px?}
  D -- no --> E
  D -- yes --> F[OpenCV k-means: dominant colours]
  F --> G[OpenCV features]
  G --> H{LLM vision configured?}
  H -- yes --> I[LLM style and category]
  H -- no --> J[k-NN vote against catalogue]
  I --> K[Find similar paintings]
  J --> K
  K --> L[Save analysis and show results with method label]
```
Natural-language search
```mermaid
flowchart TD
  Q[Query text] --> C{LLM configured?}
  C -- yes --> L[LLM extracts filters] --> V[Validate against catalogue values]
  C -- no --> R[Rule parser extracts filters]
  V --> S[Filter artworks]
  R --> S
  S --> N{Any results?}
  N -- yes --> O[Show results and interpreted filters]
  N -- no --> X[Relax one filter at a time] --> S
```
Semantic ranking
```mermaid
flowchart TD
  Q[Query] --> A{Embeddings API configured?}
  A -- yes --> E[Embed query, compare with stored vectors] --> OK{API call ok?}
  OK -- no --> L
  A -- no --> L[Local TF-IDF + LSA with mood vocabulary]
  OK -- yes --> R[Rank by cosine similarity]
  L --> R
  R --> S[Use as related results, rerank relaxed results, or fill when filters match nothing]
```
Recommendation
```mermaid
flowchart TD
  U[User] --> A{Signed in with activity or preferences?}
  A -- no --> P[Popular works]
  A -- yes --> I[Build interest counts from favourites, views, preferences]
  I --> S[Score each artwork by weighted attribute matches]
  S --> X[Exclude saved works, rank, attach reason]
```

## 6. Design notes
- Frontend and backend are separate; the SPA only talks to `/api`.
- Design tokens (colours, fonts) are CSS variables in `frontend/src/index.css`; light and dark themes switch with `data-theme`.
- Every AI-labelled result exposes its `source`/`method` so the UI never presents a rule-based result as a model result.
