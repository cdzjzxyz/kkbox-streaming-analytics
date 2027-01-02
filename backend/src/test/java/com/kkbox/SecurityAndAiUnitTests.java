package com.kkbox;

import com.kkbox.controller.AiChatController;
import com.kkbox.security.JwtUtil;
import com.kkbox.security.PasswordUtil;
import com.kkbox.service.HiveMetricsService;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.util.ReflectionTestUtils;

import java.net.InetSocketAddress;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

class SecurityAndAiUnitTests {

    @Test
    void testPbkdf2PasswordHashingAndVerification() {
        String h1 = PasswordUtil.hashPassword("MySecret123!");
        String h2 = PasswordUtil.hashPassword("MySecret123!");
        assertTrue(h1.startsWith("pbkdf2$"));
        assertNotEquals(h1, h2, "Random salt should produce distinct hashes");
        assertTrue(PasswordUtil.verifyPassword("MySecret123!", h1));
        assertTrue(PasswordUtil.verifyPassword("MySecret123!", h2));
        assertFalse(PasswordUtil.verifyPassword("WrongPass!", h1));
    }

    @Test
    void testJwtGenerationValidationAndTamperDetection() {
        JwtUtil jwtUtil = new JwtUtil();
        ReflectionTestUtils.setField(jwtUtil, "jwtSecret", "TestSecretKeyForUnitTesting2026!");
        ReflectionTestUtils.setField(jwtUtil, "expirationMs", 3600_000L);

        String token = jwtUtil.generateToken("admin", "ADMIN");
        assertNotNull(token);
        assertEquals(3, token.split("\\.").length);

        Map<String, Object> claims = jwtUtil.parseAndValidate(token);
        assertNotNull(claims);
        assertEquals("admin", claims.get("sub"));
        assertEquals("ADMIN", claims.get("role"));

        // Tampered token must be rejected
        String tampered = token.substring(0, token.length() - 2) + "xx";
        assertNull(jwtUtil.parseAndValidate(tampered));
        assertNull(jwtUtil.parseAndValidate("invalid.token"));
    }

    @Test
    void testAiControllerJacksonJsonParsing() {
        AiChatController controller = new AiChatController();
        String json = "{\"choices\": [{\"message\": {\"role\": \"assistant\", \"content\": \"\\u6d41\\u5931\\u7387\\u4e3a 30.07%\\n\\u5efa\\u8bae\\u4f18\\u5316\\u63a8\\u8350\"}}]}";
        String reply = controller.parseReplyContent(json);
        assertEquals("流失率为 30.07%\n建议优化推荐", reply);
        assertNull(controller.parseReplyContent("{\"error\": \"bad request\"}"));
    }

    @Test
    void testHiveCircuitBreakerFastFailsWhenUnreachable() {
        InetSocketAddress parsed = HiveMetricsService.parseHiveHostPort("jdbc:hive2://hive-server:10010/kkbox_db");
        assertEquals("hive-server", parsed.getHostString());
        assertEquals(10010, parsed.getPort());

        HiveMetricsService svc = new HiveMetricsService();
        ReflectionTestUtils.setField(svc, "hiveJdbcUrl", "jdbc:hive2://127.0.0.1:19999/kkbox_db");
        ReflectionTestUtils.setField(svc, "jdbcTemplate", new JdbcTemplate());

        long t0 = System.nanoTime();
        List<Map<String, Object>> r1 = svc.queryHiveSafe("SELECT 1");
        List<Map<String, Object>> r2 = svc.queryHiveSafe("SELECT 1");
        long elapsedMs = (System.nanoTime() - t0) / 1_000_000L;

        assertTrue(r1.isEmpty());
        assertTrue(r2.isEmpty());
        assertTrue(elapsedMs < 2000L, "Unreachable Hive should fast-fail via TCP probe & cooldown, took " + elapsedMs + "ms");
    }
}
