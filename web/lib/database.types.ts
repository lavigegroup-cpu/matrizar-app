export type Json =
  | string
  | number
  | boolean
  | null
  | { [key: string]: Json | undefined }
  | Json[]

export type Database = {
  __InternalSupabase: {
    PostgrestVersion: "14.5"
  }
  public: {
    Tables: {
      calibration_runs: {
        Row: {
          calibration_version: string
          completed_at: string | null
          created_by: string
          engine_version: string
          environment_notes: string | null
          exporter_version: string
          fabric: string
          format: string
          id: string
          kit_checksum: string | null
          kit_path: string | null
          machine: Json
          manifest: Json
          needle: string | null
          sample_count: number
          stabilizer: string | null
          started_at: string
          status: string
          thread: string | null
        }
        Insert: {
          calibration_version: string
          completed_at?: string | null
          created_by: string
          engine_version: string
          environment_notes?: string | null
          exporter_version: string
          fabric: string
          format: string
          id?: string
          kit_checksum?: string | null
          kit_path?: string | null
          machine?: Json
          manifest?: Json
          needle?: string | null
          sample_count?: number
          stabilizer?: string | null
          started_at?: string
          status?: string
          thread?: string | null
        }
        Update: {
          calibration_version?: string
          completed_at?: string | null
          created_by?: string
          engine_version?: string
          environment_notes?: string | null
          exporter_version?: string
          fabric?: string
          format?: string
          id?: string
          kit_checksum?: string | null
          kit_path?: string | null
          machine?: Json
          manifest?: Json
          needle?: string | null
          sample_count?: number
          stabilizer?: string | null
          started_at?: string
          status?: string
          thread?: string | null
        }
        Relationships: []
      }
      calibration_samples: {
        Row: {
          approval: string | null
          created_at: string
          defects: string[]
          export_checksum: string | null
          group_id: string
          id: string
          measured_height_mm: number | null
          measured_width_mm: number | null
          notes: string | null
          parameters_snapshot: Json
          pattern_checksum: string | null
          pattern_id: string | null
          photos: string[]
          planned_height_mm: number | null
          planned_width_mm: number | null
          result_scores: Json
          run_id: string
          stitch_type: string
          test_id: string
          updated_at: string
        }
        Insert: {
          approval?: string | null
          created_at?: string
          defects?: string[]
          export_checksum?: string | null
          group_id: string
          id?: string
          measured_height_mm?: number | null
          measured_width_mm?: number | null
          notes?: string | null
          parameters_snapshot?: Json
          pattern_checksum?: string | null
          pattern_id?: string | null
          photos?: string[]
          planned_height_mm?: number | null
          planned_width_mm?: number | null
          result_scores?: Json
          run_id: string
          stitch_type: string
          test_id: string
          updated_at?: string
        }
        Update: {
          approval?: string | null
          created_at?: string
          defects?: string[]
          export_checksum?: string | null
          group_id?: string
          id?: string
          measured_height_mm?: number | null
          measured_width_mm?: number | null
          notes?: string | null
          parameters_snapshot?: Json
          pattern_checksum?: string | null
          pattern_id?: string | null
          photos?: string[]
          planned_height_mm?: number | null
          planned_width_mm?: number | null
          result_scores?: Json
          run_id?: string
          stitch_type?: string
          test_id?: string
          updated_at?: string
        }
        Relationships: [
          {
            foreignKeyName: "calibration_samples_run_id_fkey"
            columns: ["run_id"]
            isOneToOne: false
            referencedRelation: "calibration_runs"
            referencedColumns: ["id"]
          },
        ]
      }
      digitizing_presets: {
        Row: {
          active: boolean
          art_type: Database["public"]["Enums"]["art_type"]
          fabric_id: string | null
          id: string
          parameters: Json
          style: string | null
          updated_at: string
          version: number
        }
        Insert: {
          active?: boolean
          art_type: Database["public"]["Enums"]["art_type"]
          fabric_id?: string | null
          id?: string
          parameters?: Json
          style?: string | null
          updated_at?: string
          version?: number
        }
        Update: {
          active?: boolean
          art_type?: Database["public"]["Enums"]["art_type"]
          fabric_id?: string | null
          id?: string
          parameters?: Json
          style?: string | null
          updated_at?: string
          version?: number
        }
        Relationships: []
      }
      embroidery_styles: {
        Row: { description: string; id: string; sort: number; title: string }
        Insert: { description: string; id: string; sort?: number; title: string }
        Update: { description?: string; id?: string; sort?: number; title?: string }
        Relationships: []
      }
      fabric_presets: {
        Row: {
          active: boolean
          density_max: number | null
          density_min: number | null
          fabric_id: string
          id: string
          max_stitch_mm: number | null
          min_feature_mm: number | null
          min_stitch_mm: number | null
          notes: string | null
          pull_compensation_mm: number | null
          stitch_type: Database["public"]["Enums"]["stitch_type"]
          underlay_type: string | null
          updated_at: string
          version: number
        }
        Insert: {
          active?: boolean
          density_max?: number | null
          density_min?: number | null
          fabric_id: string
          id?: string
          max_stitch_mm?: number | null
          min_feature_mm?: number | null
          min_stitch_mm?: number | null
          notes?: string | null
          pull_compensation_mm?: number | null
          stitch_type: Database["public"]["Enums"]["stitch_type"]
          underlay_type?: string | null
          updated_at?: string
          version?: number
        }
        Update: {
          active?: boolean
          density_max?: number | null
          density_min?: number | null
          fabric_id?: string
          id?: string
          max_stitch_mm?: number | null
          min_feature_mm?: number | null
          min_stitch_mm?: number | null
          notes?: string | null
          pull_compensation_mm?: number | null
          stitch_type?: Database["public"]["Enums"]["stitch_type"]
          underlay_type?: string | null
          updated_at?: string
          version?: number
        }
        Relationships: []
      }
      fabrics: {
        Row: {
          emoji: string | null
          id: string
          internal_note: string | null
          name: string
          sort: number
        }
        Insert: {
          emoji?: string | null
          id: string
          internal_note?: string | null
          name: string
          sort?: number
        }
        Update: {
          emoji?: string | null
          id?: string
          internal_note?: string | null
          name?: string
          sort?: number
        }
        Relationships: []
      }
      feedback: {
        Row: {
          created_at: string
          id: string
          note: string | null
          photo_path: string | null
          project_id: string
          rating: Database["public"]["Enums"]["feedback_rating"]
          reason: string | null
          user_id: string
        }
        Insert: {
          created_at?: string
          id?: string
          note?: string | null
          photo_path?: string | null
          project_id: string
          rating: Database["public"]["Enums"]["feedback_rating"]
          reason?: string | null
          user_id: string
        }
        Update: {
          created_at?: string
          id?: string
          note?: string | null
          photo_path?: string | null
          project_id?: string
          rating?: Database["public"]["Enums"]["feedback_rating"]
          reason?: string | null
          user_id?: string
        }
        Relationships: []
      }
      jobs: {
        Row: {
          created_at: string
          error_code: string | null
          finished_at: string | null
          id: string
          progress_pct: number
          progress_step: string | null
          project_id: string
          started_at: string | null
          status: Database["public"]["Enums"]["job_status"]
          type: Database["public"]["Enums"]["job_type"]
          user_id: string
        }
        Insert: {
          created_at?: string
          error_code?: string | null
          finished_at?: string | null
          id?: string
          progress_pct?: number
          progress_step?: string | null
          project_id: string
          started_at?: string | null
          status?: Database["public"]["Enums"]["job_status"]
          type?: Database["public"]["Enums"]["job_type"]
          user_id: string
        }
        Update: {
          created_at?: string
          error_code?: string | null
          finished_at?: string | null
          id?: string
          progress_pct?: number
          progress_step?: string | null
          project_id?: string
          started_at?: string | null
          status?: Database["public"]["Enums"]["job_status"]
          type?: Database["public"]["Enums"]["job_type"]
          user_id?: string
        }
        Relationships: []
      }
      knowledge_recommendations: {
        Row: {
          active: boolean
          body: string
          id: string
          match: Json
          severity: string
          title: string
          version: number
        }
        Insert: {
          active?: boolean
          body: string
          id?: string
          match?: Json
          severity?: string
          title: string
          version?: number
        }
        Update: {
          active?: boolean
          body?: string
          id?: string
          match?: Json
          severity?: string
          title?: string
          version?: number
        }
        Relationships: []
      }
      machine_brands: {
        Row: { id: string; name: string; sort: number }
        Insert: { id: string; name: string; sort?: number }
        Update: { id?: string; name?: string; sort?: number }
        Relationships: []
      }
      machine_model_formats: {
        Row: {
          format: Database["public"]["Enums"]["format_code"]
          model_id: string
        }
        Insert: {
          format: Database["public"]["Enums"]["format_code"]
          model_id: string
        }
        Update: {
          format?: Database["public"]["Enums"]["format_code"]
          model_id?: string
        }
        Relationships: []
      }
      machine_model_hoops: {
        Row: {
          height_mm: number
          id: string
          label: string
          model_id: string
          width_mm: number
        }
        Insert: {
          height_mm: number
          id?: string
          label: string
          model_id: string
          width_mm: number
        }
        Update: {
          height_mm?: number
          id?: string
          label?: string
          model_id?: string
          width_mm?: number
        }
        Relationships: []
      }
      machine_models: {
        Row: { brand_id: string; id: string; name: string; verified: boolean }
        Insert: { brand_id: string; id: string; name: string; verified?: boolean }
        Update: {
          brand_id?: string
          id?: string
          name?: string
          verified?: boolean
        }
        Relationships: []
      }
      plans: {
        Row: {
          active: boolean
          billing_period: Database["public"]["Enums"]["billing_period"] | null
          created_at: string
          currency: string
          features: Json
          generation_limit: number | null
          id: string
          name: string
          price_cents: number | null
          storage_limit_mb: number | null
        }
        Insert: {
          active?: boolean
          billing_period?: Database["public"]["Enums"]["billing_period"] | null
          created_at?: string
          currency?: string
          features?: Json
          generation_limit?: number | null
          id: string
          name: string
          price_cents?: number | null
          storage_limit_mb?: number | null
        }
        Update: {
          active?: boolean
          billing_period?: Database["public"]["Enums"]["billing_period"] | null
          created_at?: string
          currency?: string
          features?: Json
          generation_limit?: number | null
          id?: string
          name?: string
          price_cents?: number | null
          storage_limit_mb?: number | null
        }
        Relationships: []
      }
      profiles: {
        Row: {
          created_at: string
          default_machine_id: string | null
          email: string | null
          id: string
          is_admin: boolean
          name: string | null
          onboarding_done: boolean
          preferred_format: Database["public"]["Enums"]["format_code"]
          units: string
          updated_at: string
        }
        Insert: {
          created_at?: string
          default_machine_id?: string | null
          email?: string | null
          id: string
          is_admin?: boolean
          name?: string | null
          onboarding_done?: boolean
          preferred_format?: Database["public"]["Enums"]["format_code"]
          units?: string
          updated_at?: string
        }
        Update: {
          created_at?: string
          default_machine_id?: string | null
          email?: string | null
          id?: string
          is_admin?: boolean
          name?: string | null
          onboarding_done?: boolean
          preferred_format?: Database["public"]["Enums"]["format_code"]
          units?: string
          updated_at?: string
        }
        Relationships: []
      }
      projects: {
        Row: {
          art_type: Database["public"]["Enums"]["art_type"] | null
          background_removed: boolean
          colors: Json
          complexity: string | null
          created_at: string
          detected_colors: number | null
          embroidery_engine_version: string | null
          estimated_time_seconds: number
          fabric_id: string | null
          format: Database["public"]["Enums"]["format_code"]
          height_mm: number
          hoop_label: string | null
          id: string
          input_checksum: string | null
          is_favorite: boolean
          machine: Json
          name: string
          original_height: number | null
          original_image_path: string | null
          original_width: number | null
          parent_project_id: string | null
          pattern_checksum: string | null
          pattern_metadata: Json
          pattern_path: string | null
          pattern_status: string
          preview_image_path: string | null
          processed_height: number | null
          processed_image_path: string | null
          processed_width: number | null
          processing_engine_version: string | null
          processing_metadata: Json
          processing_status: string
          selected_palette: Json
          settings: Json
          simplification_level: string | null
          status: Database["public"]["Enums"]["project_status"]
          stitch_count: number
          style: string
          updated_at: string
          user_id: string
          version_number: number
          width_mm: number
        }
        Insert: {
          art_type?: Database["public"]["Enums"]["art_type"] | null
          background_removed?: boolean
          colors?: Json
          complexity?: string | null
          created_at?: string
          detected_colors?: number | null
          embroidery_engine_version?: string | null
          estimated_time_seconds?: number
          fabric_id?: string | null
          format: Database["public"]["Enums"]["format_code"]
          height_mm: number
          hoop_label?: string | null
          id?: string
          input_checksum?: string | null
          is_favorite?: boolean
          machine?: Json
          name: string
          original_height?: number | null
          original_image_path?: string | null
          original_width?: number | null
          parent_project_id?: string | null
          pattern_checksum?: string | null
          pattern_metadata?: Json
          pattern_path?: string | null
          pattern_status?: string
          preview_image_path?: string | null
          processed_height?: number | null
          processed_image_path?: string | null
          processed_width?: number | null
          processing_engine_version?: string | null
          processing_metadata?: Json
          processing_status?: string
          selected_palette?: Json
          settings?: Json
          simplification_level?: string | null
          status?: Database["public"]["Enums"]["project_status"]
          stitch_count?: number
          style?: string
          updated_at?: string
          user_id: string
          version_number?: number
          width_mm: number
        }
        Update: {
          art_type?: Database["public"]["Enums"]["art_type"] | null
          background_removed?: boolean
          colors?: Json
          complexity?: string | null
          created_at?: string
          detected_colors?: number | null
          embroidery_engine_version?: string | null
          estimated_time_seconds?: number
          fabric_id?: string | null
          format?: Database["public"]["Enums"]["format_code"]
          height_mm?: number
          hoop_label?: string | null
          id?: string
          input_checksum?: string | null
          is_favorite?: boolean
          machine?: Json
          name?: string
          original_height?: number | null
          original_image_path?: string | null
          original_width?: number | null
          parent_project_id?: string | null
          pattern_checksum?: string | null
          pattern_metadata?: Json
          pattern_path?: string | null
          pattern_status?: string
          preview_image_path?: string | null
          processed_height?: number | null
          processed_image_path?: string | null
          processed_width?: number | null
          processing_engine_version?: string | null
          processing_metadata?: Json
          processing_status?: string
          selected_palette?: Json
          settings?: Json
          simplification_level?: string | null
          status?: Database["public"]["Enums"]["project_status"]
          stitch_count?: number
          style?: string
          updated_at?: string
          user_id?: string
          version_number?: number
          width_mm?: number
        }
        Relationships: []
      }
      subscriptions: {
        Row: {
          cancel_at_period_end: boolean
          canceled_at: string | null
          current_period_end: string | null
          current_period_start: string | null
          cycle: number | null
          expires_at: string | null
          id: string
          interval_count: number | null
          interval_type: string | null
          offer_id: string | null
          plan_id: string | null
          product_id: string | null
          provider: string | null
          provider_identifier: string | null
          provider_subscription_id: string | null
          renews_at: string | null
          started_at: string
          status: Database["public"]["Enums"]["subscription_status"]
          updated_at: string
          user_id: string
        }
        Insert: {
          cancel_at_period_end?: boolean
          canceled_at?: string | null
          current_period_end?: string | null
          current_period_start?: string | null
          cycle?: number | null
          expires_at?: string | null
          id?: string
          interval_count?: number | null
          interval_type?: string | null
          offer_id?: string | null
          plan_id?: string | null
          product_id?: string | null
          provider?: string | null
          provider_identifier?: string | null
          provider_subscription_id?: string | null
          renews_at?: string | null
          started_at?: string
          status?: Database["public"]["Enums"]["subscription_status"]
          updated_at?: string
          user_id: string
        }
        Update: {
          cancel_at_period_end?: boolean
          canceled_at?: string | null
          current_period_end?: string | null
          current_period_start?: string | null
          cycle?: number | null
          expires_at?: string | null
          id?: string
          interval_count?: number | null
          interval_type?: string | null
          offer_id?: string | null
          plan_id?: string | null
          product_id?: string | null
          provider?: string | null
          provider_identifier?: string | null
          provider_subscription_id?: string | null
          renews_at?: string | null
          started_at?: string
          status?: Database["public"]["Enums"]["subscription_status"]
          updated_at?: string
          user_id?: string
        }
        Relationships: []
      }
      webhook_events: {
        Row: {
          created_at: string
          error_code: string | null
          event_type: Database["public"]["Enums"]["internal_commerce_event"]
          id: string
          payload_hash: string
          processed_at: string | null
          processing_status: Database["public"]["Enums"]["webhook_processing_status"]
          provider: string
          provider_event_id: string
          provider_event_name: string | null
          transaction_id: string | null
        }
        Insert: {
          created_at?: string
          error_code?: string | null
          event_type?: Database["public"]["Enums"]["internal_commerce_event"]
          id?: string
          payload_hash: string
          processed_at?: string | null
          processing_status?: Database["public"]["Enums"]["webhook_processing_status"]
          provider: string
          provider_event_id: string
          provider_event_name?: string | null
          transaction_id?: string | null
        }
        Update: {
          created_at?: string
          error_code?: string | null
          event_type?: Database["public"]["Enums"]["internal_commerce_event"]
          id?: string
          payload_hash?: string
          processed_at?: string | null
          processing_status?: Database["public"]["Enums"]["webhook_processing_status"]
          provider?: string
          provider_event_id?: string
          provider_event_name?: string | null
          transaction_id?: string | null
        }
        Relationships: []
      }
      purchases: {
        Row: {
          amount: number | null
          approved_at: string | null
          buyer_email_normalized: string
          chargeback_at: string | null
          created_at: string
          currency: string | null
          id: string
          offer_id: string | null
          payment_status: Database["public"]["Enums"]["internal_payment_status"]
          product_id: string | null
          provider: string
          provider_order_id: string | null
          provider_payment_status: string | null
          provider_subscription_id: string | null
          provider_transaction_id: string
          purchased_at: string | null
          raw_reference: Json | null
          refunded_at: string | null
          updated_at: string
          user_id: string | null
        }
        Insert: {
          amount?: number | null
          approved_at?: string | null
          buyer_email_normalized: string
          chargeback_at?: string | null
          created_at?: string
          currency?: string | null
          id?: string
          offer_id?: string | null
          payment_status?: Database["public"]["Enums"]["internal_payment_status"]
          product_id?: string | null
          provider: string
          provider_order_id?: string | null
          provider_payment_status?: string | null
          provider_subscription_id?: string | null
          provider_transaction_id: string
          purchased_at?: string | null
          raw_reference?: Json | null
          refunded_at?: string | null
          updated_at?: string
          user_id?: string | null
        }
        Update: {
          amount?: number | null
          approved_at?: string | null
          buyer_email_normalized?: string
          chargeback_at?: string | null
          created_at?: string
          currency?: string | null
          id?: string
          offer_id?: string | null
          payment_status?: Database["public"]["Enums"]["internal_payment_status"]
          product_id?: string | null
          provider?: string
          provider_order_id?: string | null
          provider_payment_status?: string | null
          provider_subscription_id?: string | null
          provider_transaction_id?: string
          purchased_at?: string | null
          raw_reference?: Json | null
          refunded_at?: string | null
          updated_at?: string
          user_id?: string | null
        }
        Relationships: []
      }
      entitlements: {
        Row: {
          created_at: string
          id: string
          plan_key: string | null
          product_key: string
          source_purchase_id: string | null
          source_subscription_id: string | null
          status: Database["public"]["Enums"]["entitlement_status"]
          updated_at: string
          user_id: string
          valid_from: string | null
          valid_until: string | null
        }
        Insert: {
          created_at?: string
          id?: string
          plan_key?: string | null
          product_key?: string
          source_purchase_id?: string | null
          source_subscription_id?: string | null
          status?: Database["public"]["Enums"]["entitlement_status"]
          updated_at?: string
          user_id: string
          valid_from?: string | null
          valid_until?: string | null
        }
        Update: {
          created_at?: string
          id?: string
          plan_key?: string | null
          product_key?: string
          source_purchase_id?: string | null
          source_subscription_id?: string | null
          status?: Database["public"]["Enums"]["entitlement_status"]
          updated_at?: string
          user_id?: string
          valid_from?: string | null
          valid_until?: string | null
        }
        Relationships: []
      }
      purchase_access_sessions: {
        Row: {
          consumed_at: string | null
          created_at: string
          expires_at: string
          id: string
          is_new_user: boolean
          provisioning_status: string
          purchase_id: string
          token_hash: string
          user_id: string | null
        }
        Insert: {
          consumed_at?: string | null
          created_at?: string
          expires_at: string
          id?: string
          is_new_user?: boolean
          provisioning_status?: string
          purchase_id: string
          token_hash: string
          user_id?: string | null
        }
        Update: {
          consumed_at?: string | null
          created_at?: string
          expires_at?: string
          id?: string
          is_new_user?: boolean
          provisioning_status?: string
          purchase_id?: string
          token_hash?: string
          user_id?: string | null
        }
        Relationships: []
      }
      commerce_audit: {
        Row: {
          created_at: string
          detail: Json | null
          entitlement_status: Database["public"]["Enums"]["entitlement_status"] | null
          error_code: string | null
          event: string
          id: string
          provider: string | null
          purchase_id: string | null
          transaction_id: string | null
          user_id: string | null
        }
        Insert: {
          created_at?: string
          detail?: Json | null
          entitlement_status?: Database["public"]["Enums"]["entitlement_status"] | null
          error_code?: string | null
          event: string
          id?: string
          provider?: string | null
          purchase_id?: string | null
          transaction_id?: string | null
          user_id?: string | null
        }
        Update: {
          created_at?: string
          detail?: Json | null
          entitlement_status?: Database["public"]["Enums"]["entitlement_status"] | null
          error_code?: string | null
          event?: string
          id?: string
          provider?: string | null
          purchase_id?: string | null
          transaction_id?: string | null
          user_id?: string | null
        }
        Relationships: []
      }
      usage_events: {
        Row: {
          created_at: string
          id: string
          operation: string
          project_id: string | null
          user_id: string
        }
        Insert: {
          created_at?: string
          id?: string
          operation: string
          project_id?: string | null
          user_id: string
        }
        Update: {
          created_at?: string
          id?: string
          operation?: string
          project_id?: string | null
          user_id?: string
        }
        Relationships: []
      }
      user_machines: {
        Row: {
          brand_text: string | null
          created_at: string
          format: Database["public"]["Enums"]["format_code"]
          hoops: Json
          id: string
          is_default: boolean
          model_id: string | null
          model_text: string | null
          updated_at: string
          user_id: string
        }
        Insert: {
          brand_text?: string | null
          created_at?: string
          format: Database["public"]["Enums"]["format_code"]
          hoops?: Json
          id?: string
          is_default?: boolean
          model_id?: string | null
          model_text?: string | null
          updated_at?: string
          user_id: string
        }
        Update: {
          brand_text?: string | null
          created_at?: string
          format?: Database["public"]["Enums"]["format_code"]
          hoops?: Json
          id?: string
          is_default?: boolean
          model_id?: string | null
          model_text?: string | null
          updated_at?: string
          user_id?: string
        }
        Relationships: []
      }
    }
    Views: { [_ in never]: never }
    Functions: {
      is_admin: { Args: Record<string, never>; Returns: boolean }
      has_active_entitlement: {
        Args: { p_user: string; p_product?: string }
        Returns: boolean
      }
    }
    Enums: {
      art_type: "nome" | "logo" | "desenho" | "ilustracao" | "outro"
      entitlement_status: "ACTIVE" | "INACTIVE" | "EXPIRED" | "REVOKED"
      internal_commerce_event:
        | "PAYMENT_APPROVED"
        | "PAYMENT_PENDING"
        | "PAYMENT_FAILED"
        | "REFUND_CONFIRMED"
        | "CHARGEBACK_CONFIRMED"
        | "SUBSCRIPTION_RENEWED"
        | "SUBSCRIPTION_CANCELED"
        | "SUBSCRIPTION_EXPIRED"
        | "UNKNOWN"
      internal_payment_status:
        | "approved"
        | "pending"
        | "failed"
        | "refunded"
        | "chargeback"
        | "unknown"
      webhook_processing_status: "received" | "processed" | "ignored" | "error"
      billing_period:
        | "mensal"
        | "trimestral"
        | "semestral"
        | "anual"
        | "vitalicio"
      feedback_rating: "otimo" | "bom" | "ajustei"
      format_code: "PES" | "DST" | "JEF" | "VP3" | "EXP" | "XXX" | "PEC"
      job_status: "queued" | "running" | "done" | "error"
      job_type: "digitize" | "process_image"
      project_status: "rascunho" | "processando" | "pronta" | "erro"
      stitch_type: "running" | "satin" | "fill"
      subscription_status: "trial" | "ativa" | "cancelada" | "expirada"
    }
    CompositeTypes: { [_ in never]: never }
  }
}
