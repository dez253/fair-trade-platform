

--
-- Name: commodities_categor_3473f7_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX commodities_categor_3473f7_idx ON public.commodities_commodity USING btree (category);


--
-- Name: commodities_commodity_default_unit_id_6a124523; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX commodities_commodity_default_unit_id_6a124523 ON public.commodities_commodity USING btree (default_unit_id);


--
-- Name: commodities_commodity_name_b99908d9_like; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX commodities_commodity_name_b99908d9_like ON public.commodities_commodity USING btree (name varchar_pattern_ops);


--
-- Name: commodities_commodity_slug_b3fac181_like; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX commodities_commodity_slug_b3fac181_like ON public.commodities_commodity USING btree (slug varchar_pattern_ops);


--
-- Name: commodities_is_acti_619304_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX commodities_is_acti_619304_idx ON public.commodities_commodity USING btree (is_active);


--
-- Name: commodities_unit_name_784993ab_like; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX commodities_unit_name_784993ab_like ON public.commodities_unit USING btree (name varchar_pattern_ops);


--
-- Name: commodities_unit_symbol_b5d45761_like; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX commodities_unit_symbol_b5d45761_like ON public.commodities_unit USING btree (symbol varchar_pattern_ops);


--
-- Name: cooperatives_cooperative_name_2bea546e_like; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX cooperatives_cooperative_name_2bea546e_like ON public.cooperatives_cooperative USING btree (name varchar_pattern_ops);


--
-- Name: cooperatives_cooperative_registration_number_6b8a4697_like; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX cooperatives_cooperative_registration_number_6b8a4697_like ON public.cooperatives_cooperative USING btree (registration_number varchar_pattern_ops);


--
-- Name: cooperatives_cooperativemembership_cooperative_id_163e7d1c; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX cooperatives_cooperativemembership_cooperative_id_163e7d1c ON public.cooperatives_cooperativemembership USING btree (cooperative_id);


--
-- Name: cooperatives_cooperativemembership_decided_by_id_5ac8f68a; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX cooperatives_cooperativemembership_decided_by_id_5ac8f68a ON public.cooperatives_cooperativemembership USING btree (decided_by_id);


--
-- Name: cooperatives_cooperativemembership_farmer_id_5db9451b; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX cooperatives_cooperativemembership_farmer_id_5db9451b ON public.cooperatives_cooperativemembership USING btree (farmer_id);


--
-- Name: cooperatives_cooperativeofficer_cooperative_id_ad0d8ae3; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX cooperatives_cooperativeofficer_cooperative_id_ad0d8ae3 ON public.cooperatives_cooperativeofficer USING btree (cooperative_id);


--
-- Name: cooperatives_cooperativeofficer_user_id_208e6ebe; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX cooperatives_cooperativeofficer_user_id_208e6ebe ON public.cooperatives_cooperativeofficer USING btree (user_id);


--
-- Name: disputes_dispute_order_id_0f24a9e3; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX disputes_dispute_order_id_0f24a9e3 ON public.disputes_dispute USING btree (order_id);


--
-- Name: disputes_dispute_raised_by_id_cc59eeb4; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX disputes_dispute_raised_by_id_cc59eeb4 ON public.disputes_dispute USING btree (raised_by_id);


--
-- Name: disputes_dispute_resolved_by_id_100fd82f; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX disputes_dispute_resolved_by_id_100fd82f ON public.disputes_dispute USING btree (resolved_by_id);


--
-- Name: django_admin_log_content_type_id_c4bce8eb; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX django_admin_log_content_type_id_c4bce8eb ON public.django_admin_log USING btree (content_type_id);


--
-- Name: django_admin_log_user_id_c564eba6; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX django_admin_log_user_id_c564eba6 ON public.django_admin_log USING btree (user_id);


--
-- Name: django_session_expire_date_a5c62663; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX django_session_expire_date_a5c62663 ON public.django_session USING btree (expire_date);


--
-- Name: django_session_session_key_c0390e0f_like; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX django_session_session_key_c0390e0f_like ON public.django_session USING btree (session_key varchar_pattern_ops);


--
-- Name: farmers_farmer_primary_commodities_commodity_id_614eceed; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX farmers_farmer_primary_commodities_commodity_id_614eceed ON public.farmers_farmer_primary_commodities USING btree (commodity_id);


--
-- Name: farmers_farmer_primary_commodities_farmer_id_5a9c9718; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX farmers_farmer_primary_commodities_farmer_id_5a9c9718 ON public.farmers_farmer_primary_commodities USING btree (farmer_id);


--
-- Name: login_attempt_lookup; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX login_attempt_lookup ON public.accounts_loginattempt USING btree (identifier, ip_address, successful, created_at DESC);


--
-- Name: market_inte_commodi_c5efca_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX market_inte_commodi_c5efca_idx ON public.market_intel_pricerecord USING btree (commodity_id, recorded_on);


--
-- Name: market_inte_distric_b0699a_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX market_inte_distric_b0699a_idx ON public.market_intel_pricerecord USING btree (district, recorded_on);


--
-- Name: market_inte_forecas_d4e868_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX market_inte_forecas_d4e868_idx ON public.market_intel_forecast USING btree (forecast_for);


--
-- Name: market_intel_forecast_commodity_id_c75c6ab1; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX market_intel_forecast_commodity_id_c75c6ab1 ON public.market_intel_forecast USING btree (commodity_id);


--
-- Name: market_intel_forecast_trained_by_id_a0da8908; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX market_intel_forecast_trained_by_id_a0da8908 ON public.market_intel_forecast USING btree (trained_by_id);


--
-- Name: market_intel_pricerecord_commodity_id_b5f8ba6f; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX market_intel_pricerecord_commodity_id_b5f8ba6f ON public.market_intel_pricerecord USING btree (commodity_id);


--
-- Name: market_intel_pricerecord_recorded_by_id_faba3006; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX market_intel_pricerecord_recorded_by_id_faba3006 ON public.market_intel_pricerecord USING btree (recorded_by_id);


--
-- Name: market_intel_pricerecord_unit_id_65899f66; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX market_intel_pricerecord_unit_id_65899f66 ON public.market_intel_pricerecord USING btree (unit_id);


--
-- Name: marketplace_commodi_42e1f5_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX marketplace_commodi_42e1f5_idx ON public.marketplace_producelisting USING btree (commodity_id, status);


--
-- Name: marketplace_producelisting_commodity_id_214870f4; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX marketplace_producelisting_commodity_id_214870f4 ON public.marketplace_producelisting USING btree (commodity_id);


--
-- Name: marketplace_producelisting_cooperative_id_0ed4c43a; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX marketplace_producelisting_cooperative_id_0ed4c43a ON public.marketplace_producelisting USING btree (cooperative_id);


--
-- Name: marketplace_producelisting_farmer_id_1ad0febc; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX marketplace_producelisting_farmer_id_1ad0febc ON public.marketplace_producelisting USING btree (farmer_id);


--
-- Name: marketplace_producelisting_reviewed_by_id_86a4841c; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX marketplace_producelisting_reviewed_by_id_86a4841c ON public.marketplace_producelisting USING btree (reviewed_by_id);


--
-- Name: marketplace_producelisting_unit_id_5f45fee4; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX marketplace_producelisting_unit_id_5f45fee4 ON public.marketplace_producelisting USING btree (unit_id);


--
-- Name: marketplace_status_0155c2_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX marketplace_status_0155c2_idx ON public.marketplace_producelisting USING btree (status, available_until);


--
-- Name: notificatio_recipie_684eac_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX notificatio_recipie_684eac_idx ON public.notifications_notification USING btree (recipient_id, is_read, created_at DESC);
