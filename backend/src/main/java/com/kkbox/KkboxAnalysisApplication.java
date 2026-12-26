package com.kkbox;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.cache.annotation.EnableCaching;

@SpringBootApplication
@EnableCaching
public class KkboxAnalysisApplication {
    public static void main(String[] args) {
        SpringApplication.run(KkboxAnalysisApplication.class, args);
    }
}
