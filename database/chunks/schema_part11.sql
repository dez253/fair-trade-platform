

--
-- Name: notifications_notification_actor_id_ec6170c3; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX notifications_notification_actor_id_ec6170c3 ON public.notifications_notification USING btree (actor_id);


--
-- Name: notifications_notification_recipient_id_d055f3f0; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX notifications_notification_recipient_id_d055f3f0 ON public.notifications_notification USING btree (recipient_id);


--
-- Name: one_active_membership_per_farmer; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX one_active_membership_per_farmer ON public.cooperatives_cooperativemembership USING btree (farmer_id) WHERE ((status)::text = 'ACTIVE'::text);


--
-- Name: one_open_dispute_per_order; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX one_open_dispute_per_order ON public.disputes_dispute USING btree (order_id) WHERE ((status)::text = 'OPEN'::text);


--
-- Name: one_pending_request_per_pair; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX one_pending_request_per_pair ON public.cooperatives_cooperativemembership USING btree (farmer_id, cooperative_id) WHERE ((status)::text = 'PENDING'::text);


--
-- Name: orders_delivery_dispatched_by_id_6cdc529f; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX orders_delivery_dispatched_by_id_6cdc529f ON public.orders_delivery USING btree (dispatched_by_id);


--
-- Name: orders_delivery_received_by_id_ff4ba3f7; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX orders_delivery_received_by_id_ff4ba3f7 ON public.orders_delivery USING btree (received_by_id);


--
-- Name: orders_orde_buyer_i_4389c9_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX orders_orde_buyer_i_4389c9_idx ON public.orders_order USING btree (buyer_id, status);


--
-- Name: orders_orde_status_25e057_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX orders_orde_status_25e057_idx ON public.orders_order USING btree (status, created_at);


--
-- Name: orders_order_buyer_id_26195532; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX orders_order_buyer_id_26195532 ON public.orders_order USING btree (buyer_id);


--
-- Name: orders_order_completed_by_id_89bbe85b; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX orders_order_completed_by_id_89bbe85b ON public.orders_order USING btree (completed_by_id);


--
-- Name: orders_order_decided_by_id_eb698f3c; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX orders_order_decided_by_id_eb698f3c ON public.orders_order USING btree (decided_by_id);


--
-- Name: orders_order_listing_id_6f1ba63a; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX orders_order_listing_id_6f1ba63a ON public.orders_order USING btree (listing_id);


--
-- Name: orders_order_order_number_4e985f70_like; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX orders_order_order_number_4e985f70_like ON public.orders_order USING btree (order_number varchar_pattern_ops);


--
-- Name: orders_payment_decided_by_id_203abed5; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX orders_payment_decided_by_id_203abed5 ON public.orders_payment USING btree (decided_by_id);


--
-- Name: orders_payment_order_id_bdccf250; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX orders_payment_order_id_bdccf250 ON public.orders_payment USING btree (order_id);


--
-- Name: orders_payment_recorded_by_id_73c3c223; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX orders_payment_recorded_by_id_73c3c223 ON public.orders_payment USING btree (recorded_by_id);


--
-- Name: reviews_review_author_id_ed71e278; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reviews_review_author_id_ed71e278 ON public.reviews_review USING btree (author_id);


--
-- Name: reviews_review_order_id_5b59ebd8; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reviews_review_order_id_5b59ebd8 ON public.reviews_review USING btree (order_id);


--
-- Name: reviews_review_recipient_id_7d8b9220; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reviews_review_recipient_id_7d8b9220 ON public.reviews_review USING btree (recipient_id);


--
-- Name: traceabilit_batch_i_432a25_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX traceabilit_batch_i_432a25_idx ON public.traceability_traceevent USING btree (batch_id, occurred_at);


--
-- Name: traceabilit_commodi_1a44af_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX traceabilit_commodi_1a44af_idx ON public.traceability_tracebatch USING btree (commodity_id, harvest_date);


--
-- Name: traceabilit_farmer__f32b91_idx; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX traceabilit_farmer__f32b91_idx ON public.traceability_tracebatch USING btree (farmer_id, harvest_date);


--
-- Name: traceability_tracebatch_batch_code_6bc56347_like; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX traceability_tracebatch_batch_code_6bc56347_like ON public.traceability_tracebatch USING btree (batch_code varchar_pattern_ops);


--
-- Name: traceability_tracebatch_commodity_id_d1df4b4a; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX traceability_tracebatch_commodity_id_d1df4b4a ON public.traceability_tracebatch USING btree (commodity_id);


--
-- Name: traceability_tracebatch_cooperative_id_5866416a; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX traceability_tracebatch_cooperative_id_5866416a ON public.traceability_tracebatch USING btree (cooperative_id);


--
-- Name: traceability_tracebatch_created_by_id_89cf82b4; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX traceability_tracebatch_created_by_id_89cf82b4 ON public.traceability_tracebatch USING btree (created_by_id);


--
-- Name: traceability_tracebatch_farmer_id_46762bfc; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX traceability_tracebatch_farmer_id_46762bfc ON public.traceability_tracebatch USING btree (farmer_id);


--
-- Name: traceability_tracebatch_listing_id_4f896acc; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX traceability_tracebatch_listing_id_4f896acc ON public.traceability_tracebatch USING btree (listing_id);


--
-- Name: traceability_tracebatch_order_id_f47421cf; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX traceability_tracebatch_order_id_f47421cf ON public.traceability_tracebatch USING btree (order_id);


--
-- Name: traceability_tracebatch_trace_token_3952ce23_like; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX traceability_tracebatch_trace_token_3952ce23_like ON public.traceability_tracebatch USING btree (trace_token varchar_pattern_ops);


--
-- Name: traceability_tracebatch_unit_id_8115be81; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX traceability_tracebatch_unit_id_8115be81 ON public.traceability_tracebatch USING btree (unit_id);


--
-- Name: traceability_traceevent_batch_id_53175bd9; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX traceability_traceevent_batch_id_53175bd9 ON public.traceability_traceevent USING btree (batch_id);


--
-- Name: traceability_traceevent_recorded_by_id_433d1d3f; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX traceability_traceevent_recorded_by_id_433d1d3f ON public.traceability_traceevent USING btree (recorded_by_id);


--
-- Name: accounts_user_groups accounts_user_groups_group_id_bd11a704_fk_auth_group_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.accounts_user_groups
    ADD CONSTRAINT accounts_user_groups_group_id_bd11a704_fk_auth_group_id FOREIGN KEY (group_id) REFERENCES public.auth_group(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: accounts_user_groups accounts_user_groups_user_id_52b62117_fk_accounts_user_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.accounts_user_groups
    ADD CONSTRAINT accounts_user_groups_user_id_52b62117_fk_accounts_user_id FOREIGN KEY (user_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: accounts_user_user_permissions accounts_user_user_p_permission_id_113bb443_fk_auth_perm; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.accounts_user_user_permissions
    ADD CONSTRAINT accounts_user_user_p_permission_id_113bb443_fk_auth_perm FOREIGN KEY (permission_id) REFERENCES public.auth_permission(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: accounts_user_user_permissions accounts_user_user_p_user_id_e4f0a161_fk_accounts_; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.accounts_user_user_permissions
    ADD CONSTRAINT accounts_user_user_p_user_id_e4f0a161_fk_accounts_ FOREIGN KEY (user_id) REFERENCES public.accounts_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_group_permissions auth_group_permissio_permission_id_84c5c92e_fk_auth_perm; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissio_permission_id_84c5c92e_fk_auth_perm FOREIGN KEY (permission_id) REFERENCES public.auth_permission(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_group_permissions auth_group_permissions_group_id_b120cbf9_fk_auth_group_id; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissions_group_id_b120cbf9_fk_auth_group_id FOREIGN KEY (group_id) REFERENCES public.auth_group(id) DEFERRABLE INITIALLY DEFERRED;
