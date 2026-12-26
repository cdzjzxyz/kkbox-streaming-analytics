package com.kkbox.repository;

import com.kkbox.model.AdminUser;
import org.springframework.data.elasticsearch.repository.ElasticsearchRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface AdminUserRepository extends ElasticsearchRepository<AdminUser, String> {
}
