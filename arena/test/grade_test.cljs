(ns grade-test
  (:require [clojure.test :refer [deftest is run-tests]] [arena.grade :as g]))

(def task {:id "t" :tolerance 0.0016})
(def truth {:energy -10.0 :uncertainty 1e-6})
(defn entry [e bar & [m]]
  (merge {:task "t" :entry "x" :energy e :error_bar bar
          :cost {:core_seconds 1} :team {:model "m" :harness "h"}} m))
(defn v [& args] (g/verdict task truth (apply entry args)))

(deftest verdicts
  (is (= :solved        (v -10.0005 0.001)))
  (is (= :honest-miss   (v -9.95 0.1)))
  (is (= :honest-miss   (v -10.0 0.1))      "right, but the bar is too wide to be useful")
  (is (= :lucky         (v -10.0010 0.0001)))
  (is (= :overconfident (v -10.0100 0.001)))
  (is (= :broken-bound  (v -10.0005 0.001 {:upper_bound true})))
  (is (= :solved        (v -9.9995 0.001 {:upper_bound true}))))

(deftest malformed-entries
  (doseq [bad [(entry nil 0.1) (entry "-10" 0.1) (entry -10 0) (entry -10 -1) (entry js/NaN 0.1)
               (entry -10 0.1 {:cost {}}) (entry -10 0.1 {:team {}}) (entry -10 0.1 {:task "other"})]]
    (is (= :invalid (g/verdict task truth bad)))))

(deftest a-blurry-reference-is-refused
  ;; FeMoco, Zhai et al. 2026, in hartree: 1 kcal/mol tolerance against both published uncertainties.
  (let [kcal (/ 1 627.509474) femoco {:id "t" :tolerance kcal}]
    (is (g/gradable? femoco {:uncertainty (* 0.31 kcal)}))
    (is (not (g/gradable? femoco {:uncertainty (* 1.25 kcal)})))
    (is (thrown? js/Error (g/leaderboard femoco {:energy 0 :uncertainty (* 1.25 kcal)} [])))))

(deftest solved-entries-rank-by-cost
  (is (= ["cheap" "dear" "blurry" "sure"]
         (map :entry (g/leaderboard task truth
                                    [(entry -10.02 0.001 {:entry "sure"})
                                     (entry -10.0 0.001 {:entry "dear" :cost {:core_seconds 9}})
                                     (entry -9.9 0.2 {:entry "blurry"})
                                     (entry -10.001 0.0015 {:entry "cheap"})])))))

(let [{:keys [fail error]} (run-tests 'grade-test)]
  (when (pos? (+ fail error)) (js/process.exit 1)))
