package com.spotify;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.cache.annotation.EnableCaching;

@SpringBootApplication
@EnableCaching
public class SpotifyAnalysisApplication {
    public static void main(String[] args) {
        SpringApplication.run(SpotifyAnalysisApplication.class, args);
    }
}
