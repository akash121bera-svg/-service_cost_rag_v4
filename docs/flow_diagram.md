# Service Costing RAG Application Flow Diagram

## Architecture Overview

```mermaid
flowchart TB
    subgraph User_Interface["User Interface (Streamlit)"]
        UI1[File Upload<br/>CSV/PDF]
        UI2[Quantity Input]
        UI3[Chat Input]
        UI4[Results Display]
    end

    subgraph Data_Processing["Data Processing Layer"]
        DP1[CSV Parser]
        DP2[PDF Extractor]
        DP3[Chunk Generator]
        DP4[Embeddings Model<br/>Sentence Transformers]
    end

    subgraph Vector_Store["Vector Store (FAISS)"]
        VS1[Chunk Embedding]
        VS2[Similarity Search]
        VS3[Context Retrieval]
    end

    subgraph Query_Processing["Query Processing"]
        QP1[Question Classifier]
        QP2[Service Cost Filter]
        QP3[Web Search Detector]
        QP4[Structured Answer Detector]
    end

    subgraph Answer_Generation["Answer Generation"]
        AG1[Structured Answer Builder]
        AG2[RAG Chain<br/>LangChain QA]
        AG3[Web Search<br/>Tavily API]
        AG4[LLM Provider<br/>Gemini/OpenAI]
    end

    subgraph Cost_Engine["Cost Calculation Engine"]
        CE1[Category Selector]
        CE2[Rate Extractor]
        CE3[Cost Calculator]
        CE4[Vendor Comparator]
    end

    UI1 --> DP1
    UI1 --> DP2
    DP1 --> DP3
    DP2 --> DP3
    DP3 --> DP4
    DP4 --> VS1
    VS1 --> VS2

    UI3 --> QP1
    QP1 --> QP2
    QP2 --> QP3
    QP2 --> QP4

    QP3 --> AG3
    QP4 --> AG1
    QP2 --> VS2
    VS2 --> VS3
    VS3 --> AG2
    AG2 --> AG4

    AG1 --> CE1
    CE1 --> CE2
    CE2 --> CE3
    CE3 --> CE4

    CE4 --> UI4
    AG3 --> UI4
    AG4 --> UI4
    UI2 --> CE3
```

## Query Flow Diagram

```mermaid
flowchart TD
    Start([User Question]) --> A{Is Service Cost<br/>Question?}
    A -->|No| E1[I can only help with<br/>service-cost topics]
    E1 --> End([End])

    A -->|Yes| B{Has Web Search<br/>Terms?}
    B -->|Yes| C{Has Location<br/>+ Service Category?}
    B -->|No| D{Has Structured<br/>Answer Terms?}

    C -->|No| E2[Please add location<br/>and service category]
    C -->|Yes| F[Tavily Web Search]
    F --> G[Filter Service-Related<br/>Results]
    G --> H[Extract Phone Numbers<br/>+ Reliability Score]
    H --> I[Build Web Answer<br/>+ Table]
    I --> End

    D -->|Yes| J[Structured CSV Answer]
    D -->|No| K{RAG Chunks<br/>Available?}

    J --> L[Calculate Costs from CSV]
    L --> M[Compare Vendors]
    M --> N[Build Comparison Table]
    N --> End

    K -->|No| O[Upload CSV/PDF first]
    O --> End

    K -->|Yes| P[Retrieve Context<br/>via FAISS]
    P --> Q[Build RAG Chain<br/>LangChain QA]
    Q --> R[LLM Answer<br/>Gemini/OpenAI]
    R --> End
```

## Data Flow - File Upload

```mermaid
flowchart LR
    subgraph Input["Upload"]
        I1[CSV File]
        I2[PDF File]
    end

    subgraph Processing["Processing"]
        P1[CSV Parser<br/>pandas]
        P2[PDF Extractor<br/>PyMuPDF]
    end

    subgraph Chunking["Chunk Generation"]
        C1[dataframe_to_chunks]
        C2[pdf_to_chunks]
        C3[chunk_text<br/>900 chars]
    end

    subgraph Embedding["Embedding"]
        E1[Sentence Transformers<br/>all-MiniLM-L6-v2]
        E2[FAISS Vector Store]
    end

    I1 --> P1
    I2 --> P2
    P1 --> C1
    P2 --> C2
    C1 --> C3
    C2 --> C3
    C3 --> E1
    E1 --> E2
```

## Cost Calculation Flow

```mermaid
flowchart TB
    subgraph Input["Inputs"]
        I1[CSV DataFrames]
        I2[Product Quantity]
    end

    subgraph Category["Shipment Category Selection"]
        C1[get_shipment_category]
        C2[Determine category<br/>based on quantity]
    end

    subgraph Rate_Extraction["Rate Extraction"]
        R1[find_vendor_matches]
        R2[get_rate_value]
        R3[Extract: packaging_rate<br/>sterilization_rate<br/>logistics_rate<br/>quality_rate<br/>warehousing_rate]
    end

    subgraph Calculation["Cost Calculation"]
        Cal1[calculate_uploaded_costs]
        Cal2[Per-unit cost × quantity]
        Cal3[Sum all service costs]
    end

    subgraph Output["Results"]
        O1[Total Service Cost<br/>per Vendor]
        O2[Sorted by Cost]
        O3[Best Option<br/>Recommendation]
    end

    I1 --> C1
    I2 --> C1
    C1 --> R1
    R1 --> R2
    R2 --> R3
    R3 --> Cal1
    Cal1 --> Cal2
    Cal2 --> Cal3
    Cal3 --> O1
    O1 --> O2
    O2 --> O3
```