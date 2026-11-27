

--
-- Name: cooperatives_cooperativeofficer cooperatives_cooperativeofficer_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cooperatives_cooperativeofficer
    ADD CONSTRAINT cooperatives_cooperativeofficer_pkey PRIMARY KEY (id);


--
-- Name: disputes_dispute disputes_dispute_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.disputes_dispute
    ADD CONSTRAINT disputes_dispute_pkey PRIMARY KEY (id);


--
-- Name: django_admin_log django_admin_log_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.django_admin_log
    ADD CONSTRAINT django_admin_log_pkey PRIMARY KEY (id);


--
-- Name: django_content_type django_content_type_app_label_model_76bd3d3b_uniq; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.django_content_type
    ADD CONSTRAINT django_content_type_app_label_model_76bd3d3b_uniq UNIQUE (app_label, model);


--
-- Name: django_content_type django_content_type_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.django_content_type
    ADD CONSTRAINT django_content_type_pkey PRIMARY KEY (id);


--
-- Name: django_migrations django_migrations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.django_migrations
    ADD CONSTRAINT django_migrations_pkey PRIMARY KEY (id);


--
-- Name: django_session django_session_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.django_session
    ADD CONSTRAINT django_session_pkey PRIMARY KEY (session_key);


--
-- Name: farmers_farmer farmers_farmer_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.farmers_farmer
    ADD CONSTRAINT farmers_farmer_pkey PRIMARY KEY (id);


--
-- Name: farmers_farmer_primary_commodities farmers_farmer_primary_c_farmer_id_commodity_id_df0950fc_uniq; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.farmers_farmer_primary_commodities
    ADD CONSTRAINT farmers_farmer_primary_c_farmer_id_commodity_id_df0950fc_uniq UNIQUE (farmer_id, commodity_id);


--
-- Name: farmers_farmer_primary_commodities farmers_farmer_primary_commodities_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.farmers_farmer_primary_commodities
    ADD CONSTRAINT farmers_farmer_primary_commodities_pkey PRIMARY KEY (id);


--
-- Name: farmers_farmer farmers_farmer_user_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.farmers_farmer
    ADD CONSTRAINT farmers_farmer_user_id_key UNIQUE (user_id);


--
-- Name: market_intel_forecast market_intel_forecast_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.market_intel_forecast
    ADD CONSTRAINT market_intel_forecast_pkey PRIMARY KEY (id);


--
-- Name: market_intel_pricerecord market_intel_pricerecord_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.market_intel_pricerecord
    ADD CONSTRAINT market_intel_pricerecord_pkey PRIMARY KEY (id);


--
-- Name: marketplace_producelisting marketplace_producelisting_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.marketplace_producelisting
    ADD CONSTRAINT marketplace_producelisting_pkey PRIMARY KEY (id);


--
-- Name: notifications_notification notifications_notification_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.notifications_notification
    ADD CONSTRAINT notifications_notification_pkey PRIMARY KEY (id);


--
-- Name: orders_delivery orders_delivery_order_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_delivery
    ADD CONSTRAINT orders_delivery_order_id_key UNIQUE (order_id);


--
-- Name: orders_delivery orders_delivery_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_delivery
    ADD CONSTRAINT orders_delivery_pkey PRIMARY KEY (id);


--
-- Name: orders_order orders_order_order_number_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_order
    ADD CONSTRAINT orders_order_order_number_key UNIQUE (order_number);


--
-- Name: orders_order orders_order_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_order
    ADD CONSTRAINT orders_order_pkey PRIMARY KEY (id);


--
-- Name: orders_payment orders_payment_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders_payment
    ADD CONSTRAINT orders_payment_pkey PRIMARY KEY (id);


--
-- Name: reviews_review reviews_review_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviews_review
    ADD CONSTRAINT reviews_review_pkey PRIMARY KEY (id);


--
-- Name: traceability_tracebatch traceability_tracebatch_batch_code_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.traceability_tracebatch
    ADD CONSTRAINT traceability_tracebatch_batch_code_key UNIQUE (batch_code);


--
-- Name: traceability_tracebatch traceability_tracebatch_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.traceability_tracebatch
    ADD CONSTRAINT traceability_tracebatch_pkey PRIMARY KEY (id);


--
-- Name: traceability_tracebatch traceability_tracebatch_trace_token_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.traceability_tracebatch
    ADD CONSTRAINT traceability_tracebatch_trace_token_key UNIQUE (trace_token);


--
-- Name: traceability_traceevent traceability_traceevent_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.traceability_traceevent
    ADD CONSTRAINT traceability_traceevent_pkey PRIMARY KEY (id);


--
-- Name: market_intel_forecast unique_forecast_per_pair_month; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.market_intel_forecast
    ADD CONSTRAINT unique_forecast_per_pair_month UNIQUE (commodity_id, district, forecast_for);


--
-- Name: cooperatives_cooperativeofficer unique_officer_assignment; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cooperatives_cooperativeofficer
    ADD CONSTRAINT unique_officer_assignment UNIQUE (user_id, cooperative_id);


--
-- Name: reviews_review unique_review_per_order_author; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviews_review
    ADD CONSTRAINT unique_review_per_order_author UNIQUE (order_id, author_id);


--
-- Name: accounts_us_email_74c8d6_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX accounts_us_email_74c8d6_idx ON public.accounts_user USING btree (email);


--
-- Name: accounts_us_role_1fa9a5_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX accounts_us_role_1fa9a5_idx ON public.accounts_user USING btree (role);


--
-- Name: accounts_user_email_b2644a56_like; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX accounts_user_email_b2644a56_like ON public.accounts_user USING btree (email varchar_pattern_ops);


--
-- Name: accounts_user_groups_group_id_bd11a704; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX accounts_user_groups_group_id_bd11a704 ON public.accounts_user_groups USING btree (group_id);


--
-- Name: accounts_user_groups_user_id_52b62117; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX accounts_user_groups_user_id_52b62117 ON public.accounts_user_groups USING btree (user_id);


--
-- Name: accounts_user_user_permissions_permission_id_113bb443; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX accounts_user_user_permissions_permission_id_113bb443 ON public.accounts_user_user_permissions USING btree (permission_id);


--
-- Name: accounts_user_user_permissions_user_id_e4f0a161; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX accounts_user_user_permissions_user_id_e4f0a161 ON public.accounts_user_user_permissions USING btree (user_id);


--
-- Name: accounts_user_username_6088629e_like; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX accounts_user_username_6088629e_like ON public.accounts_user USING btree (username varchar_pattern_ops);


--
-- Name: auth_group_name_a6ea08ec_like; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX auth_group_name_a6ea08ec_like ON public.auth_group USING btree (name varchar_pattern_ops);


--
-- Name: auth_group_permissions_group_id_b120cbf9; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX auth_group_permissions_group_id_b120cbf9 ON public.auth_group_permissions USING btree (group_id);


--
-- Name: auth_group_permissions_permission_id_84c5c92e; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX auth_group_permissions_permission_id_84c5c92e ON public.auth_group_permissions USING btree (permission_id);


--
-- Name: auth_permission_content_type_id_2f476e4b; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX auth_permission_content_type_id_2f476e4b ON public.auth_permission USING btree (content_type_id);
