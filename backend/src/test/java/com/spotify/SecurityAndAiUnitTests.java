package com.spotify;

import com.spotify.controller.AiChatController;
import com.spotify.security.JwtUtil;
import com.spotify.security.PasswordUtil;
import org.junit.jupiter.api.Test;
import org.springframework.test.util.ReflectionTestUtils;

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
}
