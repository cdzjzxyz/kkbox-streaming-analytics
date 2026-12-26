package com.spotify.config;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.spotify.security.JwtUtil;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;
import org.springframework.web.servlet.HandlerInterceptor;

import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.util.Map;

/**
 * 后端 JWT 鉴权与 RBAC 角色权限拦截器：
 * 1. 所有受保护接口必须携带合法的 Authorization: Bearer <token>
 * 2. 数据管理写操作（新建/删除/CSV导入/索引维护）仅限 ADMIN 角色
 * 3. PUT /api/users/{id} 仅允许 ADMIN 或修改本账号资料的 USER
 */
@Component
public class AuthInterceptor implements HandlerInterceptor {

    @Autowired
    private JwtUtil jwtUtil;

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler) throws Exception {
        // 放行 CORS 预检请求
        if ("OPTIONS".equalsIgnoreCase(request.getMethod())) {
            return true;
        }

        String authHeader = request.getHeader("Authorization");
        String token = null;
        if (authHeader != null && authHeader.startsWith("Bearer ")) {
            token = authHeader.substring(7).trim();
        } else if (request.getParameter("token") != null) {
            // 支持文件导出下载场景通过查询参数传 token
            token = request.getParameter("token").trim();
        }

        Map<String, Object> claims = jwtUtil.parseAndValidate(token);
        if (claims == null) {
            writeError(response, HttpServletResponse.SC_UNAUTHORIZED, "未登录或登录凭证已过期，请重新登录");
            return false;
        }

        String username = String.valueOf(claims.get("sub"));
        String role = String.valueOf(claims.get("role"));
        request.setAttribute("authUsername", username);
        request.setAttribute("authRole", role);

        String path = request.getRequestURI();
        String method = request.getMethod();

        boolean isAdmin = "ADMIN".equalsIgnoreCase(role);

        // 管理员专属接口校验
        if (!isAdmin) {
            if (path.startsWith("/api/users/maintenance")
                    || path.equals("/api/users/import")
                    || ("POST".equalsIgnoreCase(method) && path.equals("/api/users"))
                    || ("DELETE".equalsIgnoreCase(method) && path.startsWith("/api/users/"))) {
                writeError(response, HttpServletResponse.SC_FORBIDDEN, "权限不足：该操作仅限管理员执行");
                return false;
            }
            if ("PUT".equalsIgnoreCase(method) && path.startsWith("/api/users/")) {
                String targetId = path.substring("/api/users/".length());
                if (!username.equals(targetId)) {
                    writeError(response, HttpServletResponse.SC_FORBIDDEN, "权限不足：仅可编辑本人用户资料");
                    return false;
                }
            }
        }

        return true;
    }

    private void writeError(HttpServletResponse response, int status, String message) throws IOException {
        response.setStatus(status);
        response.setContentType("application/json;charset=UTF-8");
        response.getWriter().write(objectMapper.writeValueAsString(Map.of(
                "success", false,
                "error", message,
                "message", message
        )));
    }
}
