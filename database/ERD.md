# Entity Relationship Diagram (ERD)

Generated directly from `supabase_schema.sql` (the Supabase-ready `pg_dump` export).

Static versions: [PNG](ERD.png) · [PDF](ERD.pdf)

**29 tables · 227 columns · 29 primary keys · 55 foreign-key relationships.**

```mermaid
---
title: FairTradeUG Database ERD
---
erDiagram
    direction TB
    %% ===== Accounts - users, roles, verification, login throttling =====
    accounts_loginattempt {
        bigint id PK
        varchar identifier
        inet ip_address
        boolean successful
        timestamp created_at
    }
    accounts_user {
        bigint id PK
        varchar password
        timestamp last_login
        boolean is_superuser
        varchar username
        varchar first_name
        varchar last_name
        boolean is_staff
        boolean is_active
        timestamp date_joined
        varchar role
        varchar email
        varchar phone_number
        boolean is_verified
        timestamp created_at
        timestamp updated_at
    }
    accounts_user_groups {
        bigint id PK
        bigint user_id FK "-> accounts_user.id"
        integer group_id FK "-> auth_group.id"
    }
    accounts_user_user_permissions {
        bigint id PK
        bigint user_id FK "-> accounts_user.id"
        integer permission_id FK "-> auth_permission.id"
    }
    %% ===== Django framework - auth, permissions, content types, migrations =====
    auth_group {
        integer id PK
        varchar name
    }
    auth_group_permissions {
        bigint id PK
        integer group_id FK "-> auth_group.id"
        integer permission_id FK "-> auth_permission.id"
    }
    auth_permission {
        integer id PK
        varchar name
        integer content_type_id FK "-> django_content_type.id"
        varchar codename
    }
    django_admin_log {
        integer id PK
        timestamp action_time
        text object_id
        varchar object_repr
        smallint action_flag
        text change_message
        integer content_type_id FK "-> django_content_type.id"
        bigint user_id FK "-> accounts_user.id"
    }
    django_content_type {
        integer id PK
        varchar app_label
        varchar model
    }
    django_migrations {
        bigint id PK
        varchar app
        varchar name
        timestamp applied
    }
    django_session {
        varchar session_key PK
        text session_data
        timestamp expire_date
    }
    %% ===== Commodities - crops and units of measure =====
    commodities_commodity {
        bigint id PK
        varchar name
        varchar slug
        varchar category
        text description
        boolean is_active
        timestamp created_at
        timestamp updated_at
        bigint default_unit_id FK "-> commodities_unit.id"
    }
    commodities_unit {
        bigint id PK
        varchar name
        varchar symbol
    }
    %% ===== Cooperatives - co-op profiles and membership =====
    cooperatives_cooperative {
        bigint id PK
        varchar name
        varchar registration_number
        varchar district
        varchar sub_county
        varchar phone
        varchar email
        text description
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }
    cooperatives_cooperativemembership {
        bigint id PK
        varchar status
        timestamp requested_at
        timestamp decided_at
        varchar notes
        bigint cooperative_id FK "-> cooperatives_cooperative.id"
        bigint decided_by_id FK "-> accounts_user.id"
        bigint farmer_id FK "-> farmers_farmer.id"
    }
    cooperatives_cooperativeofficer {
        bigint id PK
        varchar title
        timestamp created_at
        bigint cooperative_id FK "-> cooperatives_cooperative.id"
        bigint user_id FK "-> accounts_user.id"
    }
    %% ===== Farmers - smallholder profiles =====
    farmers_farmer {
        bigint id PK
        varchar district
        varchar sub_county
        varchar parish
        numeric(8,2) land_size_acres
        timestamp created_at
        timestamp updated_at
        bigint user_id FK "-> accounts_user.id"
    }
    farmers_farmer_primary_commodities {
        bigint id PK
        bigint farmer_id FK "-> farmers_farmer.id"
        bigint commodity_id FK "-> commodities_commodity.id"
    }
    %% ===== Marketplace - produce listings =====
    marketplace_producelisting {
        bigint id PK
        numeric(12,2) quantity_available
        numeric(12,0) price_per_unit
        varchar quality_grade
        date harvest_date
        date available_until
        text description
        varchar image
        varchar status
        timestamp reviewed_at
        text review_notes
        timestamp created_at
        timestamp updated_at
        bigint commodity_id FK "-> commodities_commodity.id"
        bigint cooperative_id FK "-> cooperatives_cooperative.id"
        bigint farmer_id FK "-> farmers_farmer.id"
        bigint reviewed_by_id FK "-> accounts_user.id"
        bigint unit_id FK "-> commodities_unit.id"
    }
    %% ===== Market intelligence - prices, scores, forecasts =====
    market_intel_forecast {
        bigint id PK
        varchar district
        date forecast_for
        numeric(12,0) predicted_price
        numeric(12,2) predicted_quantity
        varchar method
        float r2_score
        float mae
        integer n_records
        timestamp created_at
        bigint commodity_id FK "-> commodities_commodity.id"
        bigint trained_by_id FK "-> accounts_user.id"
    }
    market_intel_pricerecord {
        bigint id PK
        varchar district
        varchar market
        numeric(12,0) price_per_unit
        numeric(12,2) quantity_offered
        date recorded_on
        varchar notes
        timestamp created_at
        bigint commodity_id FK "-> commodities_commodity.id"
        bigint recorded_by_id FK "-> accounts_user.id"
        bigint unit_id FK "-> commodities_unit.id"
    }
    %% ===== Orders - contracts, deliveries, payments =====
    orders_delivery {
        bigint id PK
        varchar status
        text notes
        timestamp dispatched_at
        timestamp received_at
        timestamp created_at
        timestamp updated_at
        bigint dispatched_by_id FK "-> accounts_user.id"
        bigint received_by_id FK "-> accounts_user.id"
        bigint order_id FK "-> orders_order.id"
    }
    orders_order {
        bigint id PK
        varchar order_number
        numeric(12,2) quantity
        numeric(12,0) unit_price
        varchar status
        text notes
        timestamp decided_at
        text decision_notes
        timestamp completed_at
        timestamp created_at
        timestamp updated_at
        bigint buyer_id FK "-> accounts_user.id"
        bigint completed_by_id FK "-> accounts_user.id"
        bigint decided_by_id FK "-> accounts_user.id"
        bigint listing_id FK "-> marketplace_producelisting.id"
    }
    orders_payment {
        bigint id PK
        numeric(12,0) amount
        varchar method
        varchar reference
        varchar status
        timestamp recorded_at
        timestamp decided_at
        text decision_notes
        bigint decided_by_id FK "-> accounts_user.id"
        bigint order_id FK "-> orders_order.id"
        bigint recorded_by_id FK "-> accounts_user.id"
    }
    %% ===== Traceability - batches and chain-of-custody events =====
    traceability_tracebatch {
        bigint id PK
        varchar batch_code
        varchar trace_token
        numeric(12,2) quantity
        date harvest_date
        varchar quality_grade
        text notes
        timestamp created_at
        timestamp updated_at
        bigint commodity_id FK "-> commodities_commodity.id"
        bigint cooperative_id FK "-> cooperatives_cooperative.id"
        bigint created_by_id FK "-> accounts_user.id"
        bigint farmer_id FK "-> farmers_farmer.id"
        bigint listing_id FK "-> marketplace_producelisting.id"
        bigint order_id FK "-> orders_order.id"
        bigint unit_id FK "-> commodities_unit.id"
    }
    traceability_traceevent {
        bigint id PK
        varchar event_type
        timestamp occurred_at
        text description
        varchar location
        timestamp created_at
        bigint batch_id FK "-> traceability_tracebatch.id"
        bigint recorded_by_id FK "-> accounts_user.id"
    }
    %% ===== Disputes - case management =====
    disputes_dispute {
        bigint id PK
        varchar category
        text description
        varchar status
        text resolution
        timestamp resolved_at
        timestamp created_at
        timestamp updated_at
        bigint order_id FK "-> orders_order.id"
        bigint raised_by_id FK "-> accounts_user.id"
        bigint resolved_by_id FK "-> accounts_user.id"
    }
    %% ===== Reviews - reputation and feedback =====
    reviews_review {
        bigint id PK
        smallint rating
        text comment
        timestamp created_at
        bigint author_id FK "-> accounts_user.id"
        bigint order_id FK "-> orders_order.id"
        bigint recipient_id FK "-> accounts_user.id"
    }
    %% ===== Notifications - in-app alerts =====
    notifications_notification {
        bigint id PK
        varchar verb
        varchar link
        boolean is_read
        timestamp created_at
        bigint actor_id FK "-> accounts_user.id"
        bigint recipient_id FK "-> accounts_user.id"
    }

    %% ===== relationships =====
    accounts_user ||--o{ accounts_user_groups : "user_id"
    accounts_user ||--o{ accounts_user_user_permissions : "user_id"
    accounts_user |o--o{ cooperatives_cooperativemembership : "decided_by_id"
    accounts_user ||--o{ cooperatives_cooperativeofficer : "user_id"
    accounts_user ||--o{ disputes_dispute : "raised_by_id"
    accounts_user |o--o{ disputes_dispute : "resolved_by_id"
    accounts_user ||--o{ django_admin_log : "user_id"
    accounts_user ||--o{ farmers_farmer : "user_id"
    accounts_user |o--o{ market_intel_forecast : "trained_by_id"
    accounts_user |o--o{ market_intel_pricerecord : "recorded_by_id"
    accounts_user |o--o{ marketplace_producelisting : "reviewed_by_id"
    accounts_user |o--o{ notifications_notification : "actor_id"
    accounts_user ||--o{ notifications_notification : "recipient_id"
    accounts_user |o--o{ orders_delivery : "dispatched_by_id"
    accounts_user |o--o{ orders_delivery : "received_by_id"
    accounts_user ||--o{ orders_order : "buyer_id"
    accounts_user |o--o{ orders_order : "completed_by_id"
    accounts_user |o--o{ orders_order : "decided_by_id"
    accounts_user |o--o{ orders_payment : "decided_by_id"
    accounts_user |o--o{ orders_payment : "recorded_by_id"
    accounts_user ||--o{ reviews_review : "author_id"
    accounts_user |o--o{ reviews_review : "recipient_id"
    accounts_user |o--o{ traceability_tracebatch : "created_by_id"
    accounts_user |o--o{ traceability_traceevent : "recorded_by_id"
    auth_group ||--o{ accounts_user_groups : "group_id"
    auth_group ||--o{ auth_group_permissions : "group_id"
    auth_permission ||--o{ accounts_user_user_permissions : "permission_id"
    auth_permission ||--o{ auth_group_permissions : "permission_id"
    commodities_commodity ||--o{ farmers_farmer_primary_commodities : "commodity_id"
    commodities_commodity ||--o{ market_intel_forecast : "commodity_id"
    commodities_commodity ||--o{ market_intel_pricerecord : "commodity_id"
    commodities_commodity ||--o{ marketplace_producelisting : "commodity_id"
    commodities_commodity ||--o{ traceability_tracebatch : "commodity_id"
    commodities_unit ||--o{ commodities_commodity : "default_unit_id"
    commodities_unit ||--o{ market_intel_pricerecord : "unit_id"
    commodities_unit ||--o{ marketplace_producelisting : "unit_id"
    commodities_unit ||--o{ traceability_tracebatch : "unit_id"
    cooperatives_cooperative ||--o{ cooperatives_cooperativemembership : "cooperative_id"
    cooperatives_cooperative ||--o{ cooperatives_cooperativeofficer : "cooperative_id"
    cooperatives_cooperative |o--o{ marketplace_producelisting : "cooperative_id"
    cooperatives_cooperative |o--o{ traceability_tracebatch : "cooperative_id"
    django_content_type ||--o{ auth_permission : "content_type_id"
    django_content_type |o--o{ django_admin_log : "content_type_id"
    farmers_farmer ||--o{ cooperatives_cooperativemembership : "farmer_id"
    farmers_farmer ||--o{ farmers_farmer_primary_commodities : "farmer_id"
    farmers_farmer ||--o{ marketplace_producelisting : "farmer_id"
    farmers_farmer ||--o{ traceability_tracebatch : "farmer_id"
    marketplace_producelisting ||--o{ orders_order : "listing_id"
    marketplace_producelisting |o--o{ traceability_tracebatch : "listing_id"
    orders_order ||--o{ disputes_dispute : "order_id"
    orders_order ||--o{ orders_delivery : "order_id"
    orders_order ||--o{ orders_payment : "order_id"
    orders_order ||--o{ reviews_review : "order_id"
    orders_order |o--o{ traceability_tracebatch : "order_id"
    traceability_tracebatch ||--o{ traceability_traceevent : "batch_id"
```

## How to read it

| Marker | Meaning |
|---|---|
| `PK` | Primary key |
| `FK` | Foreign key; the comment shows the referenced table and column |
| `||` | Exactly one |
| `o{` | Zero or more |
| `|o` | Zero or one (nullable foreign key) |
| solid line | Identifying relationship (standard Django foreign key) |

The `auth_*` and `django_*` entities are Django framework tables (permissions,
content types, migration history). All other entities map to the platform apps.
