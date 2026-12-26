package com.spotify.controller;

import com.spotify.security.JwtUtil;
import com.spotify.service.AdminUserService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import javax.servlet.http.HttpServletRequest;
import java.util.Map;

@RestController
@RequestMapping("/api/auth")
public class AuthController {

    @Autowired
    private AdminUserService adminUserService;

    @Autowired
    private JwtUtil jwtUtil;

    @GetMapping("/status")
    public ResponseEntity<Map<String, Object>> status() {
        return ResponseEntity.ok(adminUserService.checkStatus());
    }

    @GetMapping("/me")
    public ResponseEntity<Map<String, Object>> me(HttpServletRequest request) {
        Object username = request.getAttribute("authUsername");
        Object role = request.getAttribute("authRole");
        if (username == null) {
            return ResponseEntity.status(401).body(Map.of("success", false, "message", "未登录"));
        }
        return ResponseEntity.ok(Map.of(
                "success", true,
                "username", String.valueOf(username),
                "role", String.valueOf(role)
        ));
    }

    @PostMapping("/register")
    public ResponseEntity<Map<String, Object>> register(@RequestBody Map<String, String> request) {
        String username = request.get("username");
        String password = request.get("password");
        String email = request.get("email");

        if (username == null || password == null || username.trim().isEmpty() || password.trim().isEmpty()) {
            return ResponseEntity.badRequest().body(Map.of("success", false, "message", "用户名或密码不能为空"));
        }

        boolean success = adminUserService.register(username, password, email);
        if (success) {
            return ResponseEntity.ok(Map.of("success", true, "message", "注册成功"));
        } else {
            return ResponseEntity.badRequest().body(Map.of("success", false, "message", "用户名已存在"));
        }
    }

    @PostMapping("/login")
    public ResponseEntity<Map<String, Object>> login(@RequestBody Map<String, String> request) {
        String username = request.get("username");
        String password = request.get("password");

        if (username == null || password == null || username.isBlank() || password.isBlank()) {
            return ResponseEntity.badRequest().body(Map.of("success", false, "message", "用户名或密码不能为空"));
        }

        String role = adminUserService.loginAndGetRole(username, password);
        if (role != null) {
            String token = jwtUtil.generateToken(username.trim(), role);
            return ResponseEntity.ok(Map.of(
                    "success", true,
                    "message", "登录成功",
                    "username", username.trim(),
                    "role", role,
                    "token", token
            ));
        } else {
            Map<String, Object> status = adminUserService.checkStatus();
            String msg = "用户名或密码错误";
            if (!Boolean.TRUE.equals(status.get("canLogin")) && username.matches("\\d+")) {
                msg = "系统数据尚未导入 Elasticsearch，请先使用管理员账号导入 CSV 数据";
            }
            return ResponseEntity.status(401).body(Map.of("success", false, "message", msg));
        }
    }
}
