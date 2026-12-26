package com.spotify.repository;

import com.spotify.model.AdminUser;
import org.springframework.data.elasticsearch.repository.ElasticsearchRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface AdminUserRepository extends ElasticsearchRepository<AdminUser, String> {
}
