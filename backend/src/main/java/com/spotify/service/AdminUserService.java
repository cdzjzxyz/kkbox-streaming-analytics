package com.spotify.service;

import com.spotify.model.AdminUser;
import com.spotify.model.UserDocument;
import com.spotify.repository.AdminUserRepository;
import com.spotify.repository.EsUserRepository;
import com.spotify.security.PasswordUtil;
import org.elasticsearch.index.query.QueryBuilders;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.elasticsearch.core.ElasticsearchOperations;
import org.springframework.data.elasticsearch.core.SearchHit;
import org.springframework.data.elasticsearch.core.SearchHits;
import org.springframework.data.elasticsearch.core.query.NativeSearchQuery;
import org.springframework.data.elasticsearch.core.query.NativeSearchQueryBuilder;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

@Service
public class AdminUserService {

    private static final Logger log = LoggerFactory.getLogger(AdminUserService.class);

    @Value("${auth.admin-username:admin}")
    private String adminUsername;

    @Value("${auth.admin-password:admin123}")
    private String adminPassword;

    @Autowired
    private AdminUserRepository adminUserRepository;

    @Autowired
    private EsUserRepository esUserRepository;

    @Autowired
    private ElasticsearchOperations elasticsearchOperations;

    public boolean register(String username, String password, String email) {
        String cleanUser = username.trim();
        if (cleanUser.length() < 3 || password.length() < 6) {
            throw new IllegalArgumentException("用户名至少 3 位，密码至少 6 位");
        }
        if (adminUsername.equalsIgnoreCase(cleanUser)
                || adminUserRepository.existsById(cleanUser)
                || esUserRepository.existsById(cleanUser)) {
            return false;
        }
        AdminUser user = new AdminUser();
        user.setUsername(cleanUser);
        // PBKDF2-HMAC-SHA256 加盐哈希存储，杜绝明文密码
        user.setPassword(PasswordUtil.hashPassword(password));
        user.setEmail(email != null ? email.trim() : "");
        user.setRole("USER");
        adminUserRepository.save(user);
        return true;
    }

    /**
     * 登录验证，返回角色字符串：ADMIN / USER，失败返回 null
     */
    public String loginAndGetRole(String username, String password) {
        if (username == null || password == null) {
            return null;
        }
        String cleanUser = username.trim();

        // 1. Built-in admin account (configurable via env vars)
        if (adminUsername.equals(cleanUser) && PasswordUtil.verifyPassword(password, adminPassword)) {
            return "ADMIN";
        }

        // 2. Registered users from ES admin_users (PBKDF2 verified)
        try {
            Optional<AdminUser> userOpt = adminUserRepository.findById(cleanUser);
            if (userOpt.isPresent() && PasswordUtil.verifyPassword(password, userOpt.get().getPassword())) {
                String role = userOpt.get().getRole();
                return (role != null && !role.isEmpty()) ? role : "USER";
            }
        } catch (Exception e) {
            log.warn("admin_users lookup failed: {}", e.getMessage());
        }

        // 3. Spotify numeric user IDs for demo profile viewing (demo password: "123456")
        if (cleanUser.matches("\\d+") && "123456".equals(password)) {
            try {
                if (esUserRepository.existsById(cleanUser)) {
                    log.info("Spotify demo user login via existsById: {}", cleanUser);
                    return "USER";
                }
                Long userIdLong = Long.parseLong(cleanUser);
                NativeSearchQuery query = new NativeSearchQueryBuilder()
                        .withQuery(QueryBuilders.termQuery("user_id", userIdLong))
                        .withMaxResults(1)
                        .build();
                SearchHits<UserDocument> hits = elasticsearchOperations.search(query, UserDocument.class);
                if (hits.hasSearchHits()) {
                    log.info("Spotify demo user login via termQuery: {}", cleanUser);
                    return "USER";
                }
            } catch (Exception e) {
                log.error("ES query failed for user '{}': {}", cleanUser, e.getMessage());
            }
        }
        return null;
    }

    /**
     * 检查系统运行状态（不再泄露管理员账号密码）
     */
    public Map<String, Object> checkStatus() {
        Map<String, Object> status = new HashMap<>();
        try {
            long count = esUserRepository.count();
            status.put("elasticsearch", "connected");
            status.put("spotifyUsersCount", count);
            status.put("canLogin", count > 0);
            if (count > 0) {
                List<String> samples = new ArrayList<>();
                try {
                    NativeSearchQuery query = new NativeSearchQueryBuilder()
                            .withQuery(QueryBuilders.matchAllQuery())
                            .withMaxResults(5)
                            .withFields("user_id")
                            .build();
                    SearchHits<UserDocument> hits = elasticsearchOperations.search(query, UserDocument.class);
                    for (SearchHit<UserDocument> hit : hits) {
                        samples.add(hit.getContent().getUser_id());
                    }
                } catch (Exception ignored) {}
                status.put("sampleUserIds", samples);
            } else {
                status.put("hint", "数据未导入，请使用管理员账号登录后在数据管理页导入 CSV");
            }
        } catch (Exception e) {
            status.put("elasticsearch", "disconnected");
            status.put("error", e.getMessage());
            status.put("canLogin", false);
        }
        return status;
    }

    public boolean login(String username, String password) {
        return loginAndGetRole(username, password) != null;
    }
}
