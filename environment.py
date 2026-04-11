def step(self, action: CloudAction) -> Tuple[CloudState, float, bool, Dict[str, Any]]:
        self.step_count += 1
        reward = 0.0
        done = False
        
        a_type = action.action_type.lower()
        target = action.target.lower()

        # Rule 5: Invalid target/action (Penalty: -0.2 to stay in range)
        if target == "unknown" or a_type not in ["diagnose", "scale", "restart", "clear"]:
            reward = -0.2 
            return self._state, reward, False, {"step_result": {"score_change": reward}}

        # Rule 4: Penalty for restarting healthy (Penalty: -0.1)
        if a_type == "restart" and self._state.service_status == "healthy":
            reward = -0.1
            return self._state, reward, False, {"step_result": {"score_change": reward}}

        if self.difficulty == "hard":
            # Normalized Hard Sequence: Total = 1.0
            if a_type == "diagnose":
                self._state.diagnosed = True
                reward = 0.2
            elif a_type == "scale" and self._state.diagnosed:
                self._state.cpu = 40
                reward = 0.3
            elif a_type == "restart" and self._state.cpu <= 70:
                self._state.service_status = "healthy"
                reward = 0.3
            elif a_type == "clear" and self._state.service_status == "healthy":
                self._state.memory = 30
                reward = 0.2
                self._state.active_incidents = 0
                done = True

        elif self.difficulty == "easy":
            # One-shot Easy: Total = 1.0
            if a_type == "restart" and "service" in target:
                self._state.service_status = "healthy"
                self._state.active_incidents = 0
                reward = 1.0
                done = True

        if self.step_count >= self.max_steps:
            done = True

        return self._state, reward, done, {"step_result": {"is_correct": True, "score_change": reward}}