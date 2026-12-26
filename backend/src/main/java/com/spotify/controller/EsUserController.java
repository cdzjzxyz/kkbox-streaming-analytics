package com.spotify.controller;

import com.spotify.model.UserDocument;
import com.spotify.service.EsUserService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.data.domain.Page;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.util.StringUtils;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.Optional;

@RestController
@RequestMapping("/api/users")
public class EsUserController {

    @Autowired
    private EsUserService esUserService;

    @GetMapping("/stats")
    public ResponseEntity<Map<String, Object>> getUserStats() {
        return ResponseEntity.ok(esUserService.getUserStats());
    }

    @GetMapping("/random-sample")
    public ResponseEntity<List<UserDocument>> getRandomSample(
            @RequestParam(defaultValue = "250") int size) {
        return ResponseEntity.ok(esUserService.getRandomSample(size));
    }

    @GetMapping("/{id}")
    public ResponseEntity<UserDocument> getUserById(@PathVariable String id) {
        Optional<UserDocument> user = esUserService.getUserById(id);
        return user.map(ResponseEntity::ok).orElseGet(() -> ResponseEntity.notFound().build());
    }

    @GetMapping("/search")
    public ResponseEntity<Page<UserDocument>> searchUsers(
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) String city,
            @RequestParam(required = false) String country,
            @RequestParam(required = false) String registeredVia,
            @RequestParam(required = false) String subscriptionType,
            @RequestParam(required = false) String favoriteGenre,
            @RequestParam(required = false) String sortBy,
            @RequestParam(required = false) String sortOrder,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "10") int size) {
        String effectiveCity = StringUtils.hasText(city) ? city : country;
        String effectiveChannel = StringUtils.hasText(registeredVia) ? registeredVia : favoriteGenre;
        return ResponseEntity.ok(esUserService.searchUsers(
                keyword, effectiveCity, effectiveChannel, subscriptionType, sortBy, sortOrder, page, size));
    }

    @PostMapping
    public ResponseEntity<UserDocument> createUser(@RequestBody UserDocument user) {
        return ResponseEntity.ok(esUserService.saveUser(user));
    }

    @PutMapping("/{id}")
    public ResponseEntity<UserDocument> updateUser(@PathVariable String id, @RequestBody UserDocument user) {
        user.setUser_id(id);
        return ResponseEntity.ok(esUserService.saveUser(user));
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> deleteUser(@PathVariable String id) {
        esUserService.deleteUser(id);
        return ResponseEntity.ok().build();
    }

    @PostMapping("/import")
    public ResponseEntity<String> importCsv(@RequestParam("file") MultipartFile file) {
        try {
            int count = esUserService.importCsv(file);
            return ResponseEntity.ok("成功导入 " + count + " 条真实 KKBox 用户订阅数据至 Elasticsearch，并已同步刷新大盘缓存。");
        } catch (Exception e) {
            return ResponseEntity.status(500).body("导入失败: " + e.getMessage());
        }
    }

    @PostMapping("/maintenance/refresh")
    public ResponseEntity<Map<String, Object>> refreshIndex() {
        return ResponseEntity.ok(esUserService.refreshIndexAndClearCache());
    }

    @GetMapping("/maintenance/export")
    public ResponseEntity<byte[]> exportSnapshot(@RequestParam(defaultValue = "2000") int limit) {
        String csv = esUserService.exportUsersCsv(limit);
        byte[] bytes = ("\uFEFF" + csv).getBytes(StandardCharsets.UTF_8);
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION, "attachment; filename=\"kkbox_real_users_snapshot.csv\"")
                .contentType(MediaType.parseMediaType("text/csv; charset=UTF-8"))
                .body(bytes);
    }
}
